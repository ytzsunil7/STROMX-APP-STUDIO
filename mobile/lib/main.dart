import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:supabase_flutter/supabase_flutter.dart';
import 'api.dart';

const ink = Color(0xFF0B1220);
const panel = Color(0xFF111C2D);
const panel2 = Color(0xFF172438);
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
        await Supabase.initialize(url: config['supabaseUrl'] as String, publishableKey: config['supabasePublishableKey'] as String);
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
    title: 'STROMX APP STUDIO', debugShowCheckedModeBanner: false,
    theme: ThemeData(
      brightness: Brightness.dark, scaffoldBackgroundColor: ink,
      colorScheme: ColorScheme.fromSeed(seedColor: accent, brightness: Brightness.dark, surface: panel),
      appBarTheme: const AppBarTheme(backgroundColor: ink, elevation: 0),
      inputDecorationTheme: InputDecorationTheme(filled: true, fillColor: panel,
        border: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: const BorderSide(color: line)),
        enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: const BorderSide(color: line))),
      elevatedButtonTheme: ElevatedButtonThemeData(style: ElevatedButton.styleFrom(backgroundColor: accent, foregroundColor: Colors.white,
        padding: const EdgeInsets.symmetric(vertical: 14, horizontal: 18), shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)))),
    ),
    home: authReady ? const AuthGate() : const SetupScreen(),
  );
}

class SetupScreen extends StatelessWidget {
  const SetupScreen({super.key});
  @override
  Widget build(BuildContext context) => Scaffold(body: Center(child: Padding(padding: const EdgeInsets.all(28),
    child: Column(mainAxisSize: MainAxisSize.min, children: [
      const Icon(Icons.cloud_off_outlined, size: 48, color: accent), const SizedBox(height: 18),
      const Text('STROMX APP STUDIO', style: TextStyle(fontSize: 22, fontWeight: FontWeight.bold)),
      const SizedBox(height: 10),
      const Text('The API or Supabase settings are not available yet. Check the Render service and its SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY variables, then reopen the app.', textAlign: TextAlign.center, style: TextStyle(color: muted, height: 1.5)),
      const SizedBox(height: 18), OutlinedButton(onPressed: () => main(), child: const Text('Retry connection')),
    ]))));
}

class AuthGate extends StatelessWidget {
  const AuthGate({super.key});
  @override
  Widget build(BuildContext context) => StreamBuilder<AuthState>(
    stream: Supabase.instance.client.auth.onAuthStateChange,
    builder: (context, snapshot) => Supabase.instance.client.auth.currentSession != null ? const HomeScreen() : const LoginScreen(),
  );
}

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});
  @override
  State<LoginScreen> createState() => _LoginScreenState();
}
class _LoginScreenState extends State<LoginScreen> {
  final email = TextEditingController(), password = TextEditingController();
  bool signup = false, busy = false;
  String? error, notice;
  Future<void> submit() async {
    setState(() { busy = true; error = null; notice = null; });
    try {
      final auth = Supabase.instance.client.auth;
      if (signup) {
        final result = await auth.signUp(email: email.text.trim(), password: password.text);
        if (result.session == null) notice = 'Account created. Check your email to confirm, then sign in.';
      } else { await auth.signInWithPassword(email: email.text.trim(), password: password.text); }
    } on AuthException catch (e) { error = e.message; } catch (e) { error = e.toString(); }
    if (mounted) setState(() => busy = false);
  }
  @override
  void dispose() { email.dispose(); password.dispose(); super.dispose(); }
  @override
  Widget build(BuildContext context) => Scaffold(body: SafeArea(child: Center(child: SingleChildScrollView(
    padding: const EdgeInsets.all(24), child: ConstrainedBox(constraints: const BoxConstraints(maxWidth: 460),
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        const Icon(Icons.terminal_rounded, color: accent, size: 54), const SizedBox(height: 14),
        const Text('STROMX APP STUDIO', textAlign: TextAlign.center, style: TextStyle(fontSize: 25, fontWeight: FontWeight.w800, letterSpacing: .4)),
        const SizedBox(height: 8), const Text('Your code. Your workspace. Your next build.', textAlign: TextAlign.center, style: TextStyle(color: muted)),
        const SizedBox(height: 32), Text(signup ? 'Create account' : 'Welcome back', style: const TextStyle(fontSize: 21, fontWeight: FontWeight.bold)),
        const SizedBox(height: 16), TextField(controller: email, keyboardType: TextInputType.emailAddress, decoration: const InputDecoration(labelText: 'Email')),
        const SizedBox(height: 12), TextField(controller: password, obscureText: true, decoration: const InputDecoration(labelText: 'Password')),
        if (error != null) Padding(padding: const EdgeInsets.only(top: 12), child: Text(error!, style: const TextStyle(color: Colors.redAccent))),
        if (notice != null) Padding(padding: const EdgeInsets.only(top: 12), child: Text(notice!, style: const TextStyle(color: Colors.lightGreenAccent))),
        const SizedBox(height: 18), ElevatedButton(onPressed: busy ? null : submit, child: Text(busy ? 'Please wait…' : signup ? 'Create account' : 'Sign in')),
        TextButton(onPressed: () => setState(() { signup = !signup; error = null; notice = null; }), child: Text(signup ? 'Already have an account? Sign in' : 'New here? Create account')),
      ]))))));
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
    try { projects = await StromxApi.instance.projects(); } catch (e) { error = e.toString(); }
    if (mounted) setState(() => loading = false);
  }
  Future<void> create() async {
    final name = TextEditingController(); String language = 'html';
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
    appBar: AppBar(
      title: Row(children: [Container(width: 34, height: 34, decoration: BoxDecoration(color: accent.withOpacity(.15), borderRadius: BorderRadius.circular(10)),
        child: const Icon(Icons.terminal_rounded, color: accent, size: 21)), const SizedBox(width: 10),
        const Text('stromx', style: TextStyle(fontSize: 21, fontWeight: FontWeight.w900, letterSpacing: -.6)),
        const Text(' studio', style: TextStyle(fontSize: 15, color: muted, fontWeight: FontWeight.w500))]),
      actions: [IconButton(tooltip: 'Refresh projects', onPressed: load, icon: const Icon(Icons.refresh_rounded)),
        IconButton(tooltip: 'Sign out', onPressed: () => Supabase.instance.client.auth.signOut(), icon: const Icon(Icons.logout_rounded))],
    ),
    floatingActionButton: FloatingActionButton.extended(onPressed: create, backgroundColor: accent, foregroundColor: Colors.white,
      icon: const Icon(Icons.add_rounded), label: const Text('New project', style: TextStyle(fontWeight: FontWeight.bold))),
    body: RefreshIndicator(onRefresh: load, child: ListView(padding: const EdgeInsets.fromLTRB(18, 8, 18, 100), children: [
      Container(padding: const EdgeInsets.all(20), decoration: BoxDecoration(
        gradient: LinearGradient(colors: [const Color(0xFF173B58), panel], begin: Alignment.topLeft, end: Alignment.bottomRight),
        borderRadius: BorderRadius.circular(20), border: Border.all(color: accent.withOpacity(.28))),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [const _Tag(label: 'DEVELOPER WORKSPACE'), const Spacer(), Icon(Icons.bolt_rounded, color: Colors.lightBlue.shade200)]),
          const SizedBox(height: 18), const Text('Build something\ngreat today.', style: TextStyle(fontSize: 28, height: 1.12, fontWeight: FontWeight.w800, letterSpacing: -.6)),
          const SizedBox(height: 9), const Text('Your projects, code and cloud tools in one place.', style: TextStyle(color: Color(0xFFC1D1E1), height: 1.4)),
          const SizedBox(height: 18), Row(children: [
            _HeroAction(icon: Icons.add_rounded, label: 'New project', onTap: create),
            const SizedBox(width: 10), _HeroAction(icon: Icons.refresh_rounded, label: 'Refresh', onTap: load, outlined: true),
          ]),
        ])),
      const SizedBox(height: 24),
      Row(children: [const Text('Your projects', style: TextStyle(fontSize: 20, fontWeight: FontWeight.w800, letterSpacing: -.3)),
        const Spacer(), _Tag(label: '${projects.length} PROJECTS')]),
      const SizedBox(height: 13),
      if (loading) const Center(child: Padding(padding: EdgeInsets.all(30), child: CircularProgressIndicator()))
      else if (error != null) _InfoPanel(text: error!, action: 'Retry', onTap: load)
      else if (projects.isEmpty) Container(padding: const EdgeInsets.all(22), decoration: BoxDecoration(color: panel, borderRadius: BorderRadius.circular(18), border: Border.all(color: line)),
        child: Column(children: [const Icon(Icons.folder_open_rounded, size: 34, color: muted), const SizedBox(height: 12),
          const Text('Your workspace is empty', style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
          const SizedBox(height: 6), const Text('Create your first project and start building.', textAlign: TextAlign.center, style: TextStyle(color: muted)),
          const SizedBox(height: 14), OutlinedButton.icon(onPressed: create, icon: const Icon(Icons.add), label: const Text('Create project'))]))
      else ...projects.map((p) => _ProjectCard(project: p, onTap: () async {
        await Navigator.push(context, MaterialPageRoute(builder: (_) => ProjectScreen(id: p['id'].toString(), name: p['name'].toString())));
        load();
      })),
      const SizedBox(height: 20),
      const Text('CODING TOOLS', style: TextStyle(fontSize: 12, color: muted, letterSpacing: 1.3, fontWeight: FontWeight.bold)),
      const SizedBox(height: 12),
      const Row(children: [
        Expanded(child: _ToolTile(icon: Icons.code_rounded, title: 'Code editor', subtitle: 'Edit project files')),
        SizedBox(width: 10), Expanded(child: _ToolTile(icon: Icons.auto_awesome, title: 'AI assistant', subtitle: 'Generate code')),
      ]),
    ])),
    bottomNavigationBar: Container(decoration: const BoxDecoration(color: panel, border: Border(top: BorderSide(color: line))),
      child: SafeArea(top: false, child: Padding(padding: const EdgeInsets.symmetric(vertical: 10),
        child: Row(mainAxisAlignment: MainAxisAlignment.spaceAround, children: const [
          _NavItem(icon: Icons.grid_view_rounded, label: 'Workspace', active: true),
          _NavItem(icon: Icons.folder_copy_outlined, label: 'Projects'),
          _NavItem(icon: Icons.terminal_rounded, label: 'Console'),
          _NavItem(icon: Icons.person_outline_rounded, label: 'Account'),
        ])))),
  );
}

class _Tag extends StatelessWidget {
  const _Tag({required this.label});
  final String label;
  @override
  Widget build(BuildContext context) => Container(padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 6),
    decoration: BoxDecoration(color: accent.withOpacity(.12), borderRadius: BorderRadius.circular(30)),
    child: Text(label, style: const TextStyle(color: Color(0xFF8ED2FA), fontSize: 9, fontWeight: FontWeight.w800, letterSpacing: .7)));
}
class _HeroAction extends StatelessWidget {
  const _HeroAction({required this.icon, required this.label, required this.onTap, this.outlined = false});
  final IconData icon; final String label; final VoidCallback onTap; final bool outlined;
  @override
  Widget build(BuildContext context) => OutlinedButton.icon(onPressed: onTap, icon: Icon(icon, size: 17), label: Text(label),
    style: OutlinedButton.styleFrom(foregroundColor: Colors.white, backgroundColor: outlined ? Colors.transparent : accent,
      side: BorderSide(color: outlined ? line : accent), padding: const EdgeInsets.symmetric(horizontal: 13, vertical: 11)));
}
class _ProjectCard extends StatelessWidget {
  const _ProjectCard({required this.project, required this.onTap});
  final dynamic project; final VoidCallback onTap;
  @override
  Widget build(BuildContext context) {
    final lang = (project['language'] ?? 'unknown').toString().toUpperCase();
    return Container(margin: const EdgeInsets.only(bottom: 10), decoration: BoxDecoration(color: panel,
      borderRadius: BorderRadius.circular(16), border: Border.all(color: line)),
      child: ListTile(minVerticalPadding: 13, onTap: onTap,
        leading: Container(width: 46, height: 46, decoration: BoxDecoration(color: accent.withOpacity(.12), borderRadius: BorderRadius.circular(13)),
          child: const Icon(Icons.code_rounded, color: accent)),
        title: Text(project['name']?.toString() ?? 'Untitled project', style: const TextStyle(fontWeight: FontWeight.w700)),
        subtitle: Padding(padding: const EdgeInsets.only(top: 6), child: Row(children: [_Tag(label: lang), const SizedBox(width: 7), const Text('Open workspace', style: TextStyle(color: muted, fontSize: 11))])),
        trailing: const Icon(Icons.arrow_forward_ios_rounded, size: 15, color: muted)));
  }
}
class _ToolTile extends StatelessWidget {
  const _ToolTile({required this.icon, required this.title, required this.subtitle});
  final IconData icon; final String title, subtitle;
  @override
  Widget build(BuildContext context) => Container(padding: const EdgeInsets.all(14), decoration: BoxDecoration(color: panel,
    borderRadius: BorderRadius.circular(15), border: Border.all(color: line)),
    child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Icon(icon, color: accent, size: 22), const SizedBox(height: 12),
      Text(title, style: const TextStyle(fontWeight: FontWeight.bold)), const SizedBox(height: 3),
      Text(subtitle, style: const TextStyle(color: muted, fontSize: 11)),
    ]));
}
class _NavItem extends StatelessWidget {
  const _NavItem({required this.icon, required this.label, this.active = false});
  final IconData icon; final String label; final bool active;
  @override
  Widget build(BuildContext context) => Column(mainAxisSize: MainAxisSize.min, children: [
    Icon(icon, color: active ? accent : muted, size: 21), const SizedBox(height: 4),
    Text(label, style: TextStyle(fontSize: 10, color: active ? accent : muted, fontWeight: active ? FontWeight.bold : FontWeight.normal)),
  ]);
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
    try { await StromxApi.instance.saveFile(widget.id, selectedPath!, editor.text); _message('File saved'); }
    catch (e) { _message(e.toString()); }
    if (mounted) setState(() => saving = false);
  }
  Future<void> generate() async {
    final idea = TextEditingController();
    final value = await showDialog<String>(context: context, builder: (ctx) => AlertDialog(backgroundColor: panel,
      title: const Text('Generate with AI'), content: TextField(controller: idea, minLines: 3, maxLines: 6,
        decoration: const InputDecoration(hintText: 'Describe the app you want to build…')),
      actions: [TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Cancel')),
        ElevatedButton(onPressed: () => Navigator.pop(ctx, idea.text.trim()), child: const Text('Generate'))]));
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
      setState(() => output = 'Cloud Run is not enabled for $currentLanguage projects yet. You can still edit and save these files.');
      return;
    }
    setState(() { running = true; output = 'Checking compiler…'; });
    try {
      final supported = await StromxApi.instance.compilerLanguages();
      if (!supported.contains(currentLanguage)) {
        output = 'Cloud compiler is not currently available for $currentLanguage. Your files can still be edited and saved.';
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
      IconButton(tooltip: 'AI generate', onPressed: generating ? null : generate,
        icon: generating ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2)) : const Icon(Icons.auto_awesome)),
      IconButton(tooltip: 'Save', onPressed: saving ? null : save, icon: const Icon(Icons.save_outlined)),
    ]),
    body: loading ? const Center(child: CircularProgressIndicator()) : error != null ? _InfoPanel(text: error!, action: 'Retry', onTap: load) :
      Column(children: [
        SizedBox(height: 58, child: ListView(scrollDirection: Axis.horizontal, padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
          children: files.map((f) => Padding(padding: const EdgeInsets.only(right: 8),
            child: ChoiceChip(label: Text(f['path'].toString().split('/').last), selected: selectedPath == f['path'],
              onSelected: (_) => select(f['path'].toString())))).toList())),
        Expanded(child: Padding(padding: const EdgeInsets.fromLTRB(12, 0, 12, 10),
          child: TextField(controller: editor, expands: true, maxLines: null, minLines: null, keyboardType: TextInputType.multiline,
            style: const TextStyle(fontFamily: 'monospace', fontSize: 13, height: 1.5),
            decoration: InputDecoration(hintText: 'Select a file', contentPadding: const EdgeInsets.all(14), alignLabelWithHint: true,
              border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)))))),
        Padding(padding: const EdgeInsets.fromLTRB(12, 0, 12, 10), child: Row(children: [
          Expanded(child: OutlinedButton.icon(onPressed: saving ? null : save, icon: const Icon(Icons.save), label: Text(saving ? 'Saving…' : 'Save file'))),
          const SizedBox(width: 10), Expanded(child: ElevatedButton.icon(onPressed: running ? null : runCode,
            icon: const Icon(Icons.play_arrow), label: Text(running ? 'Running…' : 'Run code'))),
        ])),
        if (output.isNotEmpty) Container(width: double.infinity, constraints: const BoxConstraints(maxHeight: 130),
          margin: const EdgeInsets.fromLTRB(12, 0, 12, 12), padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(color: panel, borderRadius: BorderRadius.circular(12), border: Border.all(color: line)),
          child: SingleChildScrollView(child: Text(output, style: const TextStyle(fontFamily: 'monospace', fontSize: 12, color: muted)))),
      ]),
  );
}
class _InfoPanel extends StatelessWidget {
  const _InfoPanel({required this.text, this.action, this.onTap});
  final String text; final String? action; final VoidCallback? onTap;
  @override
  Widget build(BuildContext context) => Container(padding: const EdgeInsets.all(18),
    decoration: BoxDecoration(color: panel, borderRadius: BorderRadius.circular(14), border: Border.all(color: line)),
    child: Column(children: [Text(text, textAlign: TextAlign.center, style: const TextStyle(color: muted, height: 1.5)),
      if (action != null) TextButton(onPressed: onTap, child: Text(action!))]));
}
