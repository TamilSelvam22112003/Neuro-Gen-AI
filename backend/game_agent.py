"""Bounded game-task agent and adaptive difficulty policy.

The agent only selects from the fixed game catalogue. It never diagnoses,
scores health, or changes a user's medical care. If the LLM is unavailable,
the service falls back to a transparent rules-based recommendation.
"""
import json
import os
from collections import defaultdict
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app import app, connect, user_id

router = APIRouter(prefix="/api/v1/games", tags=["games-agent"])
GAME_IDS = {"memory", "attention", "pattern", "choice"}
TITLES = {
    "memory": "Memory sequence",
    "attention": "Visual attention",
    "pattern": "Pattern reasoning",
    "choice": "Response choice",
}

def _recent(uid: int):
    with connect() as db:
        rows = db.execute(
            "SELECT game_id, score, correct, attempts, duration_seconds, details "
            "FROM game_sessions WHERE user_id=? ORDER BY id DESC LIMIT 40",
            (uid,),
        ).fetchall()
    return [dict(row) for row in rows]

def _difficulty(rows, game_id: str) -> int:
    """Move one level at a time from recent game scores; default to level 2."""
    relevant = [r for r in rows if r["game_id"] == game_id][:5]
    if not relevant:
        return 2
    scores = [int(r["score"]) for r in relevant]
    average = sum(scores) / len(scores)
    last_level = 2
    try:
        details = json.loads(relevant[0].get("details") or "{}")
        last_level = max(1, min(5, int(details.get("difficulty", 2))))
    except (TypeError, ValueError, json.JSONDecodeError):
        pass
    if len(scores) >= 2 and average >= 85:
        return min(5, last_level + 1)
    if len(scores) >= 2 and average < 50:
        return max(1, last_level - 1)
    return last_level

class AgentTask(BaseModel):
    game_id: str = Field(pattern="^(memory|attention|pattern|choice)$")
    title: str = Field(min_length=1, max_length=80)
    difficulty: int = Field(ge=1, le=5)
    reason: str = Field(min_length=1, max_length=240)
    source: str = Field(pattern="^(llm_agent|rules_fallback)$")

@router.get("/difficulty")
def adaptive_difficulty(game_id: str, uid: int = Depends(user_id)):
    if game_id not in GAME_IDS:
        from fastapi import HTTPException
        raise HTTPException(422, "Unknown game.")
    rows = _recent(uid)
    level = _difficulty(rows, game_id)
    return {
        "game_id": game_id,
        "difficulty": level,
        "label": ["", "Very gentle", "Gentle", "Standard", "Challenging", "Advanced"][level],
        "basis": "recent_game_scores",
        "clinical_meaning": None,
    }

@router.get("/agent/task", response_model=AgentTask)
async def agent_task(uid: int = Depends(user_id)):
    rows = _recent(uid)
    counts = defaultdict(int)
    scores = defaultdict(list)
    for row in rows:
        counts[row["game_id"]] += 1
        scores[row["game_id"]].append(int(row["score"]))
    # The candidate set and output schema are strictly allowlisted.
    candidates = []
    for game_id in sorted(GAME_IDS):
        candidates.append({
            "game_id": game_id,
            "title": TITLES[game_id],
            "sessions": counts[game_id],
            "recent_scores": scores[game_id][:5],
            "difficulty": _difficulty(rows, game_id),
        })

    api_key = os.getenv("OPENAI_API_KEY", "")
    if api_key:
        try:
            from openai import AsyncOpenAI
            client = AsyncOpenAI(api_key=api_key)
            response = await client.responses.create(
                model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
                instructions=(
                    "You are a bounded cognitive-game task selector. Select exactly one game_id "
                    "from memory, attention, pattern, choice and a difficulty integer 1 through 5. "
                    "Use only the supplied game-session counts and game scores. Never diagnose, "
                    "infer health, claim clinical benefit, or prescribe therapy. Give a short "
                    "plain-language reason. Return JSON only with keys game_id, difficulty, reason."
                ),
                input=json.dumps({"allowed_candidates": candidates}, separators=(",", ":")),
            )
            parsed = json.loads(response.output_text)
            game_id = parsed.get("game_id")
            difficulty = int(parsed.get("difficulty"))
            reason = str(parsed.get("reason", "Suggested from recent game activity.")).strip()
            if game_id not in GAME_IDS or not 1 <= difficulty <= 5 or not reason:
                raise ValueError("Agent response outside the allowed schema.")
            return AgentTask(
                game_id=game_id,
                title=TITLES[game_id],
                difficulty=difficulty,
                reason=reason[:240],
                source="llm_agent",
            )
        except Exception:
            # Fail closed to a deterministic, safe recommendation.
            pass

    game_id = min(GAME_IDS, key=lambda key: (counts[key], key))
    return AgentTask(
        game_id=game_id,
        title=TITLES[game_id],
        difficulty=_difficulty(rows, game_id),
        reason="Suggested using your recent game history. The rules-based fallback is active.",
        source="rules_fallback",
    )

app.include_router(router)
