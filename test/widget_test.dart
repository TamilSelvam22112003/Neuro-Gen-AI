import 'package:flutter_test/flutter_test.dart';
import 'package:neuro_gen_ai/main.dart';

void main() {
  testWidgets('safety-first onboarding renders', (tester) async {
    await tester.pumpWidget(const NeuroApp());
    expect(find.text('Support that grows with you.'), findsOneWidget);
    expect(find.text('Not a diagnostic tool'), findsOneWidget);
  });
}
