import 'package:flutter_test/flutter_test.dart';
import 'package:stromx_app_studio/main.dart';

void main() {
  testWidgets('setup screen explains missing service configuration', (tester) async {
    await tester.pumpWidget(const StromxApp(authReady: false));
    expect(find.text('STROMX APP STUDIO'), findsOneWidget);
    expect(find.textContaining('SUPABASE_URL'), findsOneWidget);
  });
}
