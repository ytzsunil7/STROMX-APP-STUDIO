import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:supabase_flutter/supabase_flutter.dart';
import 'api.dart';

const ink = Color(0xFF0B1220);
const panel = Color(0xFF111C2D);
const line = Color(0xFF263449);
const accent = Color(0xFF32A7E8);
const muted = Color(0xFF9AAEC4);

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  bool authReady = false;
  try {
    final response = await http.get(Uri.parse('${StromxApi.baseUrl}/api/config')).timeout(const Duration(seconds: 12));
    if (response.statusCode == 200) {
      final config = jsonDecode(response.body) as Map<String, dynamic>;
      if (config['configured'] == true) {
        await Supabase.initialize(
          url: config['supabaseUrl'] as String,
          publishableKey: config['supabasePublishableKey'] as String,
        );
        authReady = true;
      }
    }
  } catch (_) {}
  runApp(StromxApp(authReady: authReady));
}

class StromxApp extends StatelessWidget {
  const StromxApp({super.key, required this.authReady});
  final bool authReady;
  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'STROMX APP STUDIO',
    debugShowCheckedModeBanner: false,
    theme: ThemeData(
      brightness: Brightness.dark,
      scaffoldBackgroundColor: ink,
      colorScheme: ColorScheme.fromSeed(seedColor: accent, brightness: Brightness.dark, surface: panel),
      appBarTheme: const AppBarTheme(backgroundColor: ink, elevation: 0),
      inputDecorationTheme: InputDecorationTheme(
        filled: true, fillColor: panel,
        border: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: const BorderSide(color: line)),
        enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: const BorderSide(color: line)),
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(style: ElevatedButton.styleFrom(
        backgroundColor: accent, foregroundColor: Colors.white, padding: const EdgeInsets.symmetric(vertical: 14, horizontal: 18),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
      )),
    ),
    home: authReady ? const AuthGate() : const SetupScreen(),
  );
}

class SetupScreen extends StatelessWidget {
  const SetupScreen({super.key});
  @override
  Widget build(BuildContext context) => Scaffold(body: Center(child: Padding(
    padding: const EdgeInsets.all(28),
    child: Column(mainAxisSize: MainAxisSize.min, children: [
      const Icon(Icons.cloud_off_outlined, size: 48, color: accent),
      const SizedBox(height: 18),
      const Text('STROMX APP STUDIO', style: TextStyle(fontSize: 22, fontWeight: FontWeight.bold)),
      const SizedBox(height: 10),
      const Text('The API or Supabase settings are not available yet. Check the Render service and its SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY variables, then reopen the app.', textAlign: TextAlign.center, style: TextStyle(color: muted, height: 1.5)),
      const SizedBox(height: 18),
      OutlinedButton(onPressed: () => main(), child: const Text('Retry connection')),
    ]),
  )));
}

class AuthGate extends StatelessWidget {
  const AuthGate({super.key});
  @override
  Widget build(BuildContext context) => StreamBuilder<AuthState>(
    stream: Supabase.instance.client.auth.onAuthStateChange,
    builder: (context, snapshot) {
      if (Supabase.instance.client.auth.currentSession != null) return const HomeScreen();
      return const LoginScreen();
    },
  );
}

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});
  @override
  State<LoginScreen> createState() => _LoginScreenState();
}
class _LoginScreenState extends State<LoginScreen> {
  final email = TextEditingController();
  final password = TextEditingController();
  bool signup = false, busy = false;
  String? error, notice;
  Future<void> submit() async {
    setState(() { busy = true; error = null; notice = null; });
    try {
      final auth = Supabase.instance.client.auth;
      if (signup) {
        final result = await auth.signUp(email: email.text.trim(), password: password.text);
        if (result.session == null) notice = 'Account created. Check your email to confirm, then sign in.';
      } else {
        await auth.signInWithPassword(email: email.text.trim(), password: password.text);
      }
    } on AuthException catch (e) { error = e.message; }
      catch (e) { error = e.toString(); }
    if (mounted) setState(() { busy = false; });
  }
  @override
  void dispose() { email.dispose(); password.dispose(); super.dispose(); }
  @override
  Widget build(BuildContext context) => Scaffold(body: SafeArea(child: Center(child: SingleChildScrollView(
    padding: const EdgeInsets.all(24),
    child: ConstrainedBox(constraints: const BoxConstraints(maxWidth: 460), child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      const Icon(Icons.terminal_rounded, color: accent, size: 54),
      const SizedBox(height: 14),
      const Text('STROMX APP STUDIO', textAlign: TextAlign.center, style: TextStyle(fontSize: 25, fontWeight: FontWeight.w800, letterSpacing: .4)),
      const SizedBox(height: 8),
      const Text('Build, edit and manage your projects.', textAlign: TextAlign.center, style: TextStyle(color: muted)),
      const SizedBox(height: 32),
      Text(signup ? 'Create account' : 'Welcome back', style: const TextStyle(fontSize: 21, fontWeight: FontWeight.bold)),
      const SizedBox(height: 16),
      TextField(controller: email, keyboardType: TextInputType.emailAddress, decoration: const InputDecoration(labelText: 'Email')),
      const SizedBox(height: 12),
      TextField(controller: password, obscureText: true, decoration: const InputDecoration(labelText: 'Password')),
      if (error != null) Padding(padding: const EdgeInsets.only(top: 12), child: Text(error!, style: const TextStyle(color: Colors.redAccent))),
      if (notice != null) Padding(padding: const EdgeInsets.only(top: 12), child: Text(notice!, style: const TextStyle(color: Colors.lightGreenAccent))),
      const SizedBox(height: 18),
      ElevatedButton(onPressed: busy ? null : submit, child: Text(busy ? 'Please wait…' : signup ? 'Create account' : 'Sign in')),
      TextButton(onPressed: () => setState(() { signup = !signup; error = null; notice = null; }), child: Text(signup ? 'Already have an account? Sign in' : 'New here? Create account')),
    ])),
  ))));
}

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});
  @override
  State<HomeScreen> createState() => _HomeScreenState();
}
class _HomeScreenState extends State<HomeScreen> {
  List<dynamic> projects = [];
  bool loading = true;
  String? error;
  @override
  void initState() { super.initState(); load(); }
  Future<void> load() async {
    setState(() { loading = true; error = null; });
    try { projects = await StromxApi.instance.projects(); }
    catch (e) { error = e.toString(); }
    if (mounted) setState(() { loading = false; });
  }
  Future<void> create() async {
    final name = TextEditingController();
    String language = 'html';
    final result = await showDialog<Map<String, String>>(context: context, builder: (ctx) => StatefulBuilder(builder: (ctx, setDialog) => AlertDialog(
      backgroundColor: panel, title: const Text('New project'),
      content: Column(mainAxisSize: MainAxisSize.min, children: [
        TextField(controller: name, decoration: const InputDecoration(labelText: 'Project name')),
        const SizedBox(height: 12),
        DropdownButtonFormField<String>(value: language, decoration: const InputDecoration(labelText: 'Language'),
          items: const ['html','javascript','typescript','python','java','dart','kotlin','c','cpp','go','rust'].map((x) => DropdownMenuItem(value: x, child: Text(x.toUpperCase()))).toList(),
          onChanged: (v) => setDialog(() => language = v ?? 'html')),
      ]),
      actions: [TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Cancel')),
        ElevatedButton(onPressed: () => Navigator.pop(ctx, {'name': name.text.trim(), 'language': language}), child: const Text('Create'))],
    )));
    if (result == null || result['name']!.isEmpty) return;
    try {
      final p = await StromxApi.instance.createProject(name: result['name']!, template: 'html-starter', language: result['language']!);
      if (!mounted) return;
      await Navigator.push(context, MaterialPageRoute(builder: (_) => ProjectScreen(id: p['id'].toString(), name: p['name'].toString())));
      load();
    } catch (e) { if (mounted) _message(e.toString()); }
  }
  void _message(String message) => ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));
  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('STROMX APP STUDIO', style: TextStyle(fontSize: 17, fontWeight: FontWeight.bold)),
      actions: [IconButton(onPressed: load, icon: const Icon(Icons.refresh)), IconButton(onPressed: () => Supabase.instance.client.auth.signOut(), icon: const Icon(Icons.logout))]),
    floatingActionButton: FloatingActionButton.extended(onPressed: create, backgroundColor: accent, icon: const Icon(Icons.add), label: const Text('New project')),
    body: RefreshIndicator(onRefresh: load, child: ListView(padding: const EdgeInsets.all(18), children: [
      Container(padding: const EdgeInsets.all(20), decoration: BoxDecoration(color: panel, borderRadius: BorderRadius.circular(18), border: Border.all(color: line)),
        child: const Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text('Your workspace', style: TextStyle(fontSize: 23, fontWeight: FontWeight.bold)),
          SizedBox(height: 6), Text('Create a project, edit source files and use cloud tools.', style: TextStyle(color: muted, height: 1.4)),
        ])),
      const SizedBox(height: 22),
      Row(children: [const Text('Projects', style: TextStyle(fontSize: 19, fontWeight: FontWeight.bold)), const Spacer(), Text('${projects.length}', style: const TextStyle(color: muted))]),
      const SizedBox(height: 12),
      if (loading) const Center(child: Padding(padding: EdgeInsets.all(28), child: CircularProgressIndicator()))
      else if (error != null) _InfoPanel(text: error!, action: 'Retry', onTap: load)
      else if (projects.isEmpty) const _InfoPanel(text: 'No projects yet. Tap New project to create your first app.')
      else ...projects.map((p) => Card(color: panel, shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14), side: const BorderSide(color: line)),
        child: ListTile(leading: const CircleAvatar(backgroundColor: Color(0xFF18334A), child: Icon(Icons.folder_outlined, color: accent)),
          title: Text(p['name']?.toString() ?? 'Untitled'), subtitle: Text((p['language'] ?? 'unknown').toString().toUpperCase(), style: const TextStyle(color: muted)),
          trailing: const Icon(Icons.chevron_right), onTap: () async { await Navigator.push(context, MaterialPageRoute(builder: (_) => ProjectScreen(id: p['id'].toString(), name: p['name'].toString()))); load(); }))),
    ])),
  );
}

class ProjectScreen extends StatefulWidget {
  const ProjectScreen({super.key, required this.id, required this.name});
  final String id, name;
  @override
  State<ProjectScreen> createState() => _ProjectScreenState();
}
class _ProjectScreenState extends State<ProjectScreen> {
  List<dynamic> files = [];
  String? selectedPath, error, language;
  final editor = TextEditingController();
  bool loading = true, saving = false, generating = false, running = false;
  String output = '';
  @override
  void initState() { super.initState(); load(); }
  @override
  void dispose() { editor.dispose(); super.dispose(); }
  Future<void> load() async {
    setState(() { loading = true; error = null; });
    try {
      final data = await StromxApi.instance.project(widget.id);
      files = data['files'] as List<dynamic>? ?? [];
      language = data['project']?['language']?.toString() ?? 'html';
      if (files.isNotEmpty) select(files.first['path'].toString());
    } catch (e) { error = e.toString(); }
    if (mounted) setState(() => loading = false);
  }
  void select(String path) {
    final file = files.firstWhere((f) => f['path'] == path);
    setState(() { selectedPath = path; editor.text = file['content']?.toString() ?? ''; });
  }
  Future<void> save() async {
    if (selectedPath == null) return;
    setState(() => saving = true);
    try {
      await StromxApi.instance.saveFile(widget.id, selectedPath!, editor.text);
      _message('File saved');
    } catch (e) { _message(e.toString()); }
    if (mounted) setState(() => saving = false);
  }
  Future<void> generate() async {
    final idea = TextEditingController();
    final value = await showDialog<String>(context: context, builder: (ctx) => AlertDialog(backgroundColor: panel,
      title: const Text('Generate with AI'), content: TextField(controller: idea, minLines: 3, maxLines: 6, decoration: const InputDecoration(hintText: 'Describe the app you want to build…')),
      actions: [TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Cancel')), ElevatedButton(onPressed: () => Navigator.pop(ctx, idea.text.trim()), child: const Text('Generate'))]));
    if (value == null || value.length < 10) return;
    setState(() => generating = true);
    try { final result = await StromxApi.instance.generate(widget.id, value); _message('Generated ${result['fileCount']} files'); await load(); }
    catch (e) { _message(e.toString()); }
    if (mounted) setState(() => generating = false);
  }
  Future<void> runCode() async {
    if (selectedPath == null) return;
    final currentLanguage = (language ?? 'python').toLowerCase();
    if (currentLanguage == 'html' || currentLanguage == 'javascript') {
      setState(() { output = 'Cloud Run is not enabled for $currentLanguage projects yet. You can still edit and save these files. Use a supported compiled language such as Python or TypeScript to run code.'; });
      return;
    }
    setState(() { running = true; output = 'Checking compiler…'; });
    try {
      final supported = await StromxApi.instance.compilerLanguages();
      if (!supported.contains(currentLanguage)) {
        output = 'Cloud compiler is not currently available for $currentLanguage. Your files can still be edited and saved. Choose a language shown as available by the cloud compiler.';
      } else {
        output = 'Running…';
        final result = await StromxApi.instance.execute(currentLanguage, editor.text);
        output = result['output']?.toString() ?? 'No output';
      }
    } catch (e) { output = e.toString(); }
    if (mounted) setState(() => running = false);
  }
  void _message(String value) => ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(value)));
  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: Text(widget.name, overflow: TextOverflow.ellipsis), actions: [
      IconButton(tooltip: 'AI generate', onPressed: generating ? null : generate, icon: generating ? const SizedBox(width: 18,height: 18,child: CircularProgressIndicator(strokeWidth: 2)) : const Icon(Icons.auto_awesome)),
      IconButton(tooltip: 'Save', onPressed: saving ? null : save, icon: const Icon(Icons.save_outlined)),
    ]),
    body: loading ? const Center(child: CircularProgressIndicator()) : error != null ? _InfoPanel(text: error!, action: 'Retry', onTap: load) :
      Column(children: [
        SizedBox(height: 58, child: ListView(scrollDirection: Axis.horizontal, padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
          children: files.map((f) => Padding(padding: const EdgeInsets.only(right: 8), child: ChoiceChip(label: Text(f['path'].toString().split('/').last), selected: selectedPath == f['path'], onSelected: (_) => select(f['path'].toString())))).toList())),
        Expanded(child: Padding(padding: const EdgeInsets.fromLTRB(12, 0, 12, 10), child: TextField(controller: editor, expands: true, maxLines: null, minLines: null, keyboardType: TextInputType.multiline, style: const TextStyle(fontFamily: 'monospace', fontSize: 13, height: 1.5),
          decoration: InputDecoration(hintText: 'Select a file', contentPadding: const EdgeInsets.all(14), alignLabelWithHint: true, border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)))))),
        Padding(padding: const EdgeInsets.fromLTRB(12, 0, 12, 10), child: Row(children: [
          Expanded(child: OutlinedButton.icon(onPressed: saving ? null : save, icon: const Icon(Icons.save), label: Text(saving ? 'Saving…' : 'Save file'))),
          const SizedBox(width: 10),
          Expanded(child: ElevatedButton.icon(onPressed: running ? null : runCode, icon: const Icon(Icons.play_arrow), label: Text(running ? 'Running…' : 'Run code'))),
        ])),
        if (output.isNotEmpty) Container(width: double.infinity, constraints: const BoxConstraints(maxHeight: 130), margin: const EdgeInsets.fromLTRB(12, 0, 12, 12), padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(color: panel, borderRadius: BorderRadius.circular(12), border: Border.all(color: line)), child: SingleChildScrollView(child: Text(output, style: const TextStyle(fontFamily: 'monospace', fontSize: 12, color: muted)))),
      ]),
  );
}

class _InfoPanel extends StatelessWidget {
  const _InfoPanel({required this.text, this.action, this.onTap});
  final String text;
  final String? action;
  final VoidCallback? onTap;
  @override
  Widget build(BuildContext context) => Container(padding: const EdgeInsets.all(18), decoration: BoxDecoration(color: panel, borderRadius: BorderRadius.circular(14), border: Border.all(color: line)),
    child: Column(children: [Text(text, textAlign: TextAlign.center, style: const TextStyle(color: muted, height: 1.5)), if (action != null) TextButton(onPressed: onTap, child: Text(action!))]));
}
