import 'dart:async';
import 'dart:math';
import 'package:flutter/material.dart';
import 'api_service.dart';

const _teal = Color(0xFF087E80);
const _navy = Color(0xFF17243A);

class GameHub extends StatefulWidget {
  final ApiService api;
  const GameHub({super.key, required this.api});
  @override State<GameHub> createState() => _GameHubState();
}
class _GameHubState extends State<GameHub> {
  bool loading = true;
  String? error;
  List<Map<String, dynamic>> history = [];
  Map<String, dynamic>? assignment;
  @override void initState() { super.initState(); refresh(); }
  Future<void> refresh() async {
    setState(() { loading = true; error = null; });
    try {
      final sessions = await widget.api.gameSessions();
      final task = await widget.api.nextGameTask();
      if (!mounted) return;
      setState(() { history = sessions; assignment = task; });
    } catch (e) {
      if (!mounted) return;
      setState(() => error = e.toString());
    } finally { if (mounted) setState(() => loading = false); }
  }
  @override Widget build(BuildContext context) => RefreshIndicator(
    onRefresh: refresh,
    child: ListView(padding: const EdgeInsets.all(16), children: [
      Container(padding: const EdgeInsets.all(20), decoration: BoxDecoration(color: _navy, borderRadius: BorderRadius.circular(20)), child: const Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Icon(Icons.psychology_alt, color: Colors.white, size: 32), SizedBox(height: 10),
        Text('Cognitive training studio', style: TextStyle(color: Colors.white, fontSize: 22, fontWeight: FontWeight.bold)),
        SizedBox(height: 6), Text('Short, touchscreen activities. Results are saved to your account when connected to your server.', style: TextStyle(color: Colors.white70, height: 1.4)),
      ])),
      const SizedBox(height: 16),
      if (loading) const Center(child: CircularProgressIndicator()),
      if (error != null) Card(child: Padding(padding: const EdgeInsets.all(12), child: Text('Could not load training history: $error'))),
      if (assignment != null) Card(child: ListTile(
        onTap: () => _open(context, assignment!['game_id'].toString(), suggestedDifficulty: (assignment!['difficulty'] as num?)?.toInt()),
        leading: const CircleAvatar(child: Icon(Icons.auto_awesome)),
        title: const Text('Suggested next activity'),
        subtitle: Text('${assignment!['title'] ?? 'Start a short activity'} • Level ${assignment!['difficulty'] ?? 2} • ${assignment!['source'] == 'llm_agent' ? 'AI-selected' : 'history fallback'}\n${assignment!['reason'] ?? 'A suggested activity based on your recent sessions.'}'),
      )),
      const Text('Choose an activity', style: TextStyle(fontSize: 19, fontWeight: FontWeight.bold)),
      const SizedBox(height: 8),
      _GameTile(icon: Icons.grid_view_rounded, title: 'Memory sequence', detail: 'Remember and repeat a sequence of tiles.', tag: 'Working memory', onTap: () => _open(context, 'memory')),
      _GameTile(icon: Icons.visibility, title: 'Visual attention', detail: 'Find the target symbol among distractors.', tag: 'Selective attention', onTap: () => _open(context, 'attention')),
      _GameTile(icon: Icons.pattern, title: 'Pattern reasoning', detail: 'Choose the next item in a simple sequence.', tag: 'Pattern recognition', onTap: () => _open(context, 'pattern')),
      _GameTile(icon: Icons.bolt, title: 'Response choice', detail: 'Respond to a changing visual prompt.', tag: 'Decision response', onTap: () => _open(context, 'choice')),
      const SizedBox(height: 12),
      const Text('Recent sessions', style: TextStyle(fontSize: 19, fontWeight: FontWeight.bold)),
      if (history.isEmpty) const Card(child: Padding(padding: EdgeInsets.all(14), child: Text('No completed activities yet. Your sessions will appear here.'))),
      ...history.take(8).map((s) => Card(child: ListTile(
        leading: const Icon(Icons.check_circle_outline, color: _teal),
        title: Text((s['game_title'] ?? s['game_id'] ?? 'Training activity').toString()),
        subtitle: Text('Score: ${s['score'] ?? 0}% • ${s['duration_seconds'] ?? 0}s • ${s['created_at'] ?? ''}'),
      ))),
      const Padding(padding: EdgeInsets.only(top: 12), child: Text('These activities are for general cognitive practice. Scores are game performance metrics, not neurological measurements, diagnoses or evidence of clinical improvement.', style: TextStyle(fontSize: 12, color: Colors.black54))),
    ]),
  );
  void _open(BuildContext context, String game, {int? suggestedDifficulty}) async {
    var difficulty = suggestedDifficulty ?? 2;
    if (suggestedDifficulty == null) {
      try {
        final settings = await widget.api.gameDifficulty(game);
        difficulty = (settings['difficulty'] as num?)?.toInt() ?? 2;
      } catch (_) {
        difficulty = 2;
      }
    }
    if (!context.mounted) return;
    final saved = await Navigator.push<bool>(context, MaterialPageRoute(
      builder: (_) => _GamePlayPage(api: widget.api, gameId: game, difficulty: difficulty),
    ));
    if (saved == true) refresh();
  }
}
class _GameTile extends StatelessWidget {
  final IconData icon; final String title, detail, tag; final VoidCallback onTap;
  const _GameTile({required this.icon, required this.title, required this.detail, required this.tag, required this.onTap});
  @override Widget build(BuildContext context) => Card(child: ListTile(
    onTap: onTap, leading: CircleAvatar(backgroundColor: _teal.withValues(alpha: .12), child: Icon(icon, color: _teal)),
    title: Text(title, style: const TextStyle(fontWeight: FontWeight.bold)), subtitle: Text('$detail\n$tag'), isThreeLine: true,
    trailing: const Icon(Icons.play_circle_outline, color: _teal, size: 28),
  ));
}
class _GamePlayPage extends StatefulWidget {
  final ApiService api; final String gameId; final int difficulty;
  const _GamePlayPage({required this.api, required this.gameId, required this.difficulty});
  @override State<_GamePlayPage> createState() => _GamePlayPageState();
}
class _GamePlayPageState extends State<_GamePlayPage> {
  final random = Random();
  int round = 0, correct = 0, attempts = 0;
  late DateTime started;
  late List<int> sequence;
  late List<int> options;
  late int target;
  bool busy = false, finished = false, revealSequence = true;
  Timer? revealTimer;
  String feedback = 'Complete the rounds at your own pace.';
  String get title => {'memory':'Memory sequence','attention':'Visual attention','pattern':'Pattern reasoning','choice':'Response choice'}[widget.gameId] ?? 'Cognitive activity';
  int get totalRounds => 3 + widget.difficulty;
  @override void initState() { super.initState(); started = DateTime.now(); _nextRound(); }
  void _nextRound() {
    round++;
    if (widget.gameId == 'memory') {
      sequence = List.generate(min(7, 2 + widget.difficulty + (round > 3 ? 1 : 0)).toInt(), (_) => random.nextInt(4));
      target = sequence.last; options = [0, 1, 2, 3]..shuffle(random);
      revealSequence = true;
      revealTimer?.cancel();
      revealTimer = Timer(const Duration(seconds: 2), () { if (mounted && !finished) setState(() => revealSequence = false); });
    } else if (widget.gameId == 'attention') {
      target = random.nextInt(8); options = List.generate(6 + widget.difficulty * 2, (_) => random.nextInt(8)); options[random.nextInt(options.length)] = target;
    } else if (widget.gameId == 'pattern') {
      target = (4 + widget.difficulty).isEven ? 0 : 1; options = [0, 1, 2, 3]..shuffle(random);
    } else {
      target = random.nextInt(8); options = List.generate(3 + widget.difficulty, (_) => random.nextInt(8)); options[random.nextInt(options.length)] = target;
    }
    feedback = widget.gameId == 'memory' ? 'Memorise the sequence, then tap its final tile.' :
      widget.gameId == 'attention' ? 'Find the symbol shown at the top.' :
      widget.gameId == 'pattern' ? 'Sequence: circle, square, circle, square. What comes next?' :
      'Select the symbol that matches the prompt.';
    setState(() {});
  }
  void _answer(int answer) {
    if (finished || busy) return;
    attempts++;
    if (answer == target) correct++;
    if (round >= totalRounds) { _finish(); }
    else {
      setState(() => feedback = answer == target ? 'Correct. Next round.' : 'Not quite. Continue to the next round.');
      Future.delayed(const Duration(milliseconds: 650), () { if (mounted && !finished) _nextRound(); });
    }
  }
  Future<void> _finish() async {
    finished = true;
    setState(() { busy = true; feedback = 'Saving your session…'; });
    final duration = DateTime.now().difference(started).inSeconds;
    final score = attempts == 0 ? 0 : (correct * 100 / attempts).round();
    try {
      await widget.api.saveGameSession(gameId: widget.gameId, score: score, correct: correct, attempts: attempts, durationSeconds: duration, details: {'rounds': round, 'input_mode': 'touch', 'difficulty': widget.difficulty});
      if (!mounted) return;
      setState(() { busy = false; feedback = 'Session saved. Score: $score%. This score reflects this game only.'; });
    } catch (e) {
      if (!mounted) return;
      setState(() { busy = false; feedback = 'Session completed, but could not be saved: $e'; });
    }
  }
  @override void dispose() { revealTimer?.cancel(); super.dispose(); }
  @override Widget build(BuildContext context) {
    final isMemory = widget.gameId == 'memory';
    final prompt = target;
    final patternPrompt = List.generate(4 + widget.difficulty, (i) => i.isEven ? '○' : '□').join('  ');
    return Scaffold(appBar: AppBar(title: Text(title)), body: ListView(padding: const EdgeInsets.all(20), children: [
      Row(mainAxisAlignment: MainAxisAlignment.spaceBetween, children: [Text('Round ${min(round, totalRounds)} of $totalRounds • Level ${widget.difficulty}', style: const TextStyle(fontWeight: FontWeight.bold)), Text('Correct: $correct / $attempts')]),
      const SizedBox(height: 12), LinearProgressIndicator(value: min(round, totalRounds) / totalRounds, minHeight: 8),
      const SizedBox(height: 24), Text(feedback, textAlign: TextAlign.center, style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w600)),
      const SizedBox(height: 24),
      if (isMemory) ...[
        const Text('Memorise the sequence', textAlign: TextAlign.center),
        const SizedBox(height: 12),
        if (revealSequence) Wrap(alignment: WrapAlignment.center, spacing: 12, children: sequence.map((v) => _symbol(v, 54)).toList())
        else const Center(child: Text('Sequence hidden', style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold))),
        const SizedBox(height: 20), const Text('Which tile was last?', textAlign: TextAlign.center),
        Wrap(alignment: WrapAlignment.center, spacing: 12, children: List.generate(4, (i) => _choice(i))),
      ] else if (widget.gameId == 'attention') ...[
        const Text('Find this symbol', textAlign: TextAlign.center), Center(child: _symbol(prompt, 72)), const SizedBox(height: 18),
        Wrap(alignment: WrapAlignment.center, spacing: 8, runSpacing: 8, children: options.map((v) => _choice(v)).toList()),
      ] else if (widget.gameId == 'pattern') ...[
        Text('$patternPrompt  ?', textAlign: TextAlign.center, style: const TextStyle(fontSize: 34, letterSpacing: 3)),
        const SizedBox(height: 18), Wrap(alignment: WrapAlignment.center, spacing: 12, children: List.generate(4, (i) => _choice(i))),
      ] else ...[
        const Text('Match the prompt symbol', textAlign: TextAlign.center), Center(child: _symbol(prompt, 72)), const SizedBox(height: 18),
        Wrap(alignment: WrapAlignment.center, spacing: 12, children: List.generate(4, (i) => _choice(i))),
      ],
      const SizedBox(height: 28),
      if (finished && !busy) FilledButton(onPressed: () => Navigator.pop(context, true), child: const Text('Return to training')),
      if (busy) const Center(child: CircularProgressIndicator()),
      const Text('Take a break if you feel tired, frustrated or uncomfortable.', textAlign: TextAlign.center, style: TextStyle(fontSize: 12, color: Colors.black54)),
    ]));
  }
  Widget _choice(int value) => InkWell(onTap: finished || busy || (widget.gameId == 'memory' && revealSequence) ? null : () => _answer(value), borderRadius: BorderRadius.circular(14),
    child: Container(width: 64, height: 64, decoration: BoxDecoration(color: _teal.withValues(alpha: .10), borderRadius: BorderRadius.circular(14), border: Border.all(color: _teal.withValues(alpha: .3))), child: Center(child: _symbol(value, 30))));
  Widget _symbol(int value, double size) {
    const icons = [Icons.circle, Icons.square, Icons.change_history, Icons.star, Icons.hexagon, Icons.diamond, Icons.favorite, Icons.pentagon];
    return Icon(icons[value % icons.length], size: size, color: _teal);
  }
}
