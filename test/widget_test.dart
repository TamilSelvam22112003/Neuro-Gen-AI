import 'package:flutter_test/flutter_test.dart';
import 'package:neuro_gen_ai/api_service.dart';
import 'package:neuro_gen_ai/main.dart';

void main() {
  test('server address is normalized', () {
    expect(ApiService.normalizeUrl(' 192.168.1.10 '), 'http://192.168.1.10:8000');
    expect(ApiService.normalizeUrl('192.168.1.10:9000/'), 'http://192.168.1.10:9000');
    expect(ApiService.normalizeUrl('https://example.org'), 'https://example.org');
    expect(ApiService.normalizeUrl('demo.onrender.com'), 'https://demo.onrender.com');
    expect(ApiService.normalizeUrl(''), isNull);
    expect(ApiService.normalizeUrl('ftp://example.org'), isNull);
  });

  test('offline demo keeps a journal without a server', () async {
    final api = ApiService()..demo = true;
    await api.addProgress('Communication', 4, 'test');
    expect((await api.progress()).length, 1);
    expect(await api.report(), contains('4.0/5'));
    expect(await api.chat('hello'), contains('Offline demo'));
  });

  test('Google sign-in without a server stays on the phone', () async {
    final api = ApiService();
    await api.signInWithGoogle(null);
    expect(api.demo, isTrue);
  });

  testWidgets('safety-first onboarding renders', (tester) async {
    await tester.pumpWidget(const NeuroApp());
    expect(find.text('Support that grows with you.'), findsOneWidget);
    expect(find.text('Not a diagnostic tool'), findsOneWidget);
  });
}
