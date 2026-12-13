import 'dart:async';
import 'package:camera/camera.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:google_sign_in/google_sign_in.dart';
import 'api_service.dart';
import 'game_hub.dart';

const teal=Color(0xFF087E80), navy=Color(0xFF17243A), bg=Color(0xFFF3F7F8);
void main()=>runApp(const NeuroApp());

class NeuroApp extends StatelessWidget {
 const NeuroApp({super.key});
 @override Widget build(BuildContext context)=>MaterialApp(title:'Neuro-Gen AI',debugShowCheckedModeBanner:false,theme:ThemeData(useMaterial3:true,colorScheme:ColorScheme.fromSeed(seedColor:teal),scaffoldBackgroundColor:bg),home:const WelcomePage());
}
class WelcomePage extends StatefulWidget { const WelcomePage({super.key}); @override State<WelcomePage> createState()=>_WelcomePageState(); }
class _WelcomePageState extends State<WelcomePage>{
 bool privacy=false,guardian=false,camera=false;
 @override Widget build(BuildContext context)=>Scaffold(body:SafeArea(child:ListView(padding:const EdgeInsets.all(24),children:[
  const SizedBox(height:24),const Icon(Icons.psychology_alt_rounded,size:70,color:teal),const SizedBox(height:24),
  const Text('Support that grows with you.',style:TextStyle(fontSize:30,fontWeight:FontWeight.w800,color:navy)),
  const SizedBox(height:12),const Text('A caregiver-focused space for developmental observations, educational resources and progress tracking.',style:TextStyle(fontSize:16,height:1.5,color:Colors.black54)),
  const SizedBox(height:20),const Notice(icon:Icons.shield_outlined,title:'Privacy first',body:'Camera check-in is optional. This prototype shows a live preview only and does not record or upload video.'),
  const Notice(icon:Icons.health_and_safety_outlined,title:'Not a diagnostic tool',body:'A two-minute camera session cannot identify a neurological condition. The app will not assign a diagnosis or treatment.'),
  const Notice(icon:Icons.family_restroom,title:'Caregiver-led',body:'For a child, a parent or authorized guardian must provide consent and supervise use.'),
  CheckboxListTile(value:privacy,onChanged:(v)=>setState(()=>privacy=v??false),title:const Text('I understand the privacy and safety notice.'),contentPadding:EdgeInsets.zero),
  CheckboxListTile(value:guardian,onChanged:(v)=>setState(()=>guardian=v??false),title:const Text('I am an adult user or the child’s parent/authorized guardian.'),contentPadding:EdgeInsets.zero),
  SwitchListTile(value:camera,onChanged:(v)=>setState(()=>camera=v),title:const Text('Enable optional guided camera check-in'),subtitle:const Text('You choose when to start it; no automated disorder classification.'),contentPadding:EdgeInsets.zero),
  const SizedBox(height:12),
  FilledButton(
    onPressed: (privacy && guardian)
        ? () => Navigator.pushReplacement(
              context,
              MaterialPageRoute(builder: (_) => AuthPage(cameraEnabled: camera)),
            )
        : null,
    child: const Text('Continue'),
  ),
  const SizedBox(height:10),const Text('For urgent symptoms or emergencies, contact emergency medical services. Do not use this app for urgent care.',textAlign:TextAlign.center,style:TextStyle(fontSize:12,color:Colors.black54))
 ])));
}
class Notice extends StatelessWidget{
 final IconData icon;final String title,body;const Notice({super.key,required this.icon,required this.title,required this.body});
 @override Widget build(BuildContext context)=>Card(child:Padding(padding:const EdgeInsets.all(15),child:Row(crossAxisAlignment:CrossAxisAlignment.start,children:[Icon(icon,color:teal,size:25),const SizedBox(width:12),Expanded(child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[Text(title,style:const TextStyle(fontWeight:FontWeight.bold)),const SizedBox(height:5),Text(body,style:const TextStyle(color:Colors.black54,height:1.4))]))])));
}
class AuthPage extends StatefulWidget{final bool cameraEnabled;const AuthPage({super.key,required this.cameraEnabled});@override State<AuthPage> createState()=>_AuthPageState();}
class _AuthPageState extends State<AuthPage>{
 final api=ApiService();final email=TextEditingController(),password=TextEditingController(),name=TextEditingController(),server=TextEditingController();
 bool signup=false,busy=false;String? error;
 String? connection;
 @override void initState(){super.initState();api.loadBaseUrl().then((_){if(mounted&&api.baseUrl!=ApiService.defaultUrl)server.text=api.baseUrl;});}
 Future<void> testServer()async{
  setState((){busy=true;error=null;connection=null;});
  try{await api.setBaseUrl(server.text);await api.checkHealth();if(mounted){if(api.baseUrl!=ApiService.defaultUrl)server.text=api.baseUrl;setState(()=>connection='Connected to the server.');}
  }catch(e){if(mounted)setState(()=>error=e.toString().replaceFirst('Exception: ',''));}finally{if(mounted)setState(()=>busy=false);}
 }
 Future<void> submit()async{
  setState((){busy=true;error=null;connection=null;});
  try{await api.setBaseUrl(server.text);if(signup){final created=await api.register(email.text.trim(),password.text,name.text.trim());if(!created){if(mounted)setState(()=>error='Account created. Verify your email using the link we sent, then sign in.');return;}}else{await api.login(email.text.trim(),password.text);}
   if(!mounted)return;Navigator.pushReplacement(context,MaterialPageRoute(builder:(_)=>HomePage(api:api,cameraEnabled:widget.cameraEnabled)));
  }catch(e){if(mounted)setState(()=>error=e.toString().replaceFirst('Exception: ',''));}finally{if(mounted)setState(()=>busy=false);}
 }
 Future<void> resendVerification()async{
  setState((){busy=true;error=null;});
  try{await api.setBaseUrl(server.text);await api.requestEmailVerification(email.text.trim());if(mounted)setState(()=>error='If this account needs verification, a new email has been sent.');}
  catch(e){if(mounted)setState(()=>error=e.toString().replaceFirst('Exception: ',''));}
  finally{if(mounted)setState(()=>busy=false);}
 }
 Future<void> resetPassword()async{
  setState((){busy=true;error=null;});
  try{await api.setBaseUrl(server.text);await api.requestPasswordReset(email.text.trim());if(mounted)setState(()=>error='If an account exists for this email, password reset instructions have been sent.');}
  catch(e){if(mounted)setState(()=>error=e.toString().replaceFirst('Exception: ',''));}
  finally{if(mounted)setState(()=>busy=false);}
 }
 Future<void> googleSignIn()async{
  setState((){busy=true;error=null;connection=null;});
  try{
   await api.setBaseUrl(server.text);
   final webClientId=await api.googleWebClientId();
   final google=GoogleSignIn(scopes:const ['email'],serverClientId:webClientId);
   await google.signOut(); // Always show the account picker.
   final account=await google.signIn();
   if(account==null)return; // Cancelled by the user.
   await api.signInWithGoogle((await account.authentication).idToken);
   if(!mounted)return;
   if(api.demo)ScaffoldMessenger.of(context).showSnackBar(SnackBar(content:Text('Signed in as ${account.email}. Entries stay on this phone until you close the app.')));
   Navigator.pushReplacement(context,MaterialPageRoute(builder:(_)=>HomePage(api:api,cameraEnabled:widget.cameraEnabled)));
  }on PlatformException catch(e){if(mounted)setState(()=>error='Google sign-in failed (${e.code}). Check the OAuth setup in the README.');
  }catch(e){if(mounted)setState(()=>error=e.toString().replaceFirst('Exception: ',''));}finally{if(mounted)setState(()=>busy=false);}
 }
 @override void dispose(){server.dispose();email.dispose();password.dispose();name.dispose();super.dispose();}
 @override Widget build(BuildContext context)=>Scaffold(appBar:AppBar(title:const Text('Your account')),body:ListView(padding:const EdgeInsets.all(22),children:[
  Text(signup?'Create your account':'Welcome back',style:const TextStyle(fontSize:27,fontWeight:FontWeight.w800,color:navy)),
  const SizedBox(height:20),if(signup)TextField(controller:name,decoration:const InputDecoration(labelText:'Display name')),
  if(signup)const SizedBox(height:12),TextField(controller:email,keyboardType:TextInputType.emailAddress,decoration:const InputDecoration(labelText:'Email')),
  const SizedBox(height:12),TextField(controller:password,obscureText:true,decoration:const InputDecoration(labelText:'Password (minimum 10 characters)')),
  const SizedBox(height:12),TextField(controller:server,keyboardType:TextInputType.url,autocorrect:false,decoration:const InputDecoration(labelText:'Server address',helperText:'e.g. your-app.onrender.com or 192.168.1.10:8000')),
  Align(alignment:Alignment.centerLeft,child:TextButton.icon(onPressed:busy?null:testServer,icon:const Icon(Icons.wifi_tethering),label:const Text('Test connection'))),
  if(connection!=null)Text(connection!,style:const TextStyle(color:teal)),
  if(error!=null)Padding(padding:const EdgeInsets.only(top:12),child:Text(error!,style:const TextStyle(color:Colors.red))),
  const SizedBox(height:18),FilledButton(onPressed:busy?null:submit,child:Text(busy?'Please wait':signup?'Create account':'Sign in')),
  if(!signup)Align(alignment:Alignment.centerRight,child:TextButton(onPressed:busy?null:resetPassword,child:const Text('Forgot password?'))),
  if(signup)Align(alignment:Alignment.centerRight,child:TextButton(onPressed:busy?null:resendVerification,child:const Text('Resend verification email'))),
  OutlinedButton.icon(onPressed:busy?null:googleSignIn,icon:const Icon(Icons.account_circle_outlined),label:const Text('Continue with Google')),
  OutlinedButton(onPressed:busy?null:(){api.demo=true;Navigator.pushReplacement(context,MaterialPageRoute(builder:(_)=>HomePage(api:api,cameraEnabled:widget.cameraEnabled)));},child:const Text('Try offline demo (no server)')),
  TextButton(onPressed:()=>setState((){signup=!signup;error=null;}),child:Text(signup?'Already registered? Sign in':'New user? Create account')),
  const Text('Prototype only: do not enter identifiable child medical information.',textAlign:TextAlign.center,style:TextStyle(fontSize:12,color:Colors.black54))
 ]));
}
class HomePage extends StatefulWidget{final ApiService api;final bool cameraEnabled;const HomePage({super.key,required this.api,required this.cameraEnabled});@override State<HomePage> createState()=>_HomePageState();}
class _HomePageState extends State<HomePage>{
 int index=0;String focus='Communication';
 @override Widget build(BuildContext context){
  final pages=[Dashboard(api:widget.api,focus:focus,onFocus:(v)=>setState(()=>focus=v),cameraEnabled:widget.cameraEnabled),GameHub(api:widget.api),Assistant(api:widget.api),ProgressPage(api:widget.api),Profile(focus:focus,onSignOut:()=>Navigator.pushAndRemoveUntil(context,MaterialPageRoute(builder:(_)=>const WelcomePage()),(_)=>false))];
  return Scaffold(appBar:AppBar(title:const Text('Neuro-Gen AI',style:TextStyle(fontWeight:FontWeight.w800)),actions:const [Padding(padding:EdgeInsets.only(right:18),child:Icon(Icons.health_and_safety_outlined,color:teal))]),body:pages[index],bottomNavigationBar:NavigationBar(selectedIndex:index,onDestinationSelected:(v)=>setState(()=>index=v),destinations:const[NavigationDestination(icon:Icon(Icons.home_outlined),label:'Home'),NavigationDestination(icon:Icon(Icons.extension_outlined),label:'Games'),NavigationDestination(icon:Icon(Icons.chat_outlined),label:'AI assistant'),NavigationDestination(icon:Icon(Icons.insights_outlined),label:'Progress'),NavigationDestination(icon:Icon(Icons.person_outline),label:'Profile')]));
 }
}
class Dashboard extends StatelessWidget{
 final ApiService api;final String focus;final ValueChanged<String> onFocus;final bool cameraEnabled;
 const Dashboard({super.key,required this.api,required this.focus,required this.onFocus,required this.cameraEnabled});
 @override Widget build(BuildContext context)=>ListView(padding:const EdgeInsets.all(17),children:[
  Container(padding:const EdgeInsets.all(20),decoration:BoxDecoration(color:navy,borderRadius:BorderRadius.circular(22)),child:const Text('A little progress matters.\n\nRecord observations, explore resources and prepare questions for your care team.',style:TextStyle(color:Colors.white,fontSize:18,height:1.4))),
  const SizedBox(height:18),const Text('Choose your support area',style:TextStyle(fontWeight:FontWeight.w800,fontSize:18)),
  const SizedBox(height:10),Wrap(spacing:8,runSpacing:8,children:['Communication','Movement','Learning & attention','Daily living','General wellbeing'].map((s)=>ChoiceChip(label:Text(s),selected:focus==s,onSelected:(_)=>onFocus(s))).toList()),
  const SizedBox(height:14),
  if(cameraEnabled)Card(child:ListTile(leading:const Icon(Icons.camera_alt_outlined,color:teal),title:const Text('Guided camera check-in'),subtitle:const Text('Optional two-minute live preview; no diagnosis or recording.'),trailing:const Icon(Icons.chevron_right),onTap:()=>Navigator.push(context,MaterialPageRoute(builder:(_)=>const CameraPage())))),
  Card(child:ListTile(leading:const Icon(Icons.add_chart,color:teal),title:const Text('Record a progress check-in'),subtitle:const Text('Save a personal observation to your account.'),onTap:()=>Navigator.push(context,MaterialPageRoute(builder:(_)=>EntryPage(api:api))))),
  const Card(child:ListTile(leading:Icon(Icons.menu_book_outlined,color:teal),title:Text('Caregiver learning library'),subtitle:Text('General educational suggestions; not prescribed therapy.'))),
  const Padding(padding:EdgeInsets.all(8),child:Text('Support area is chosen by the user. It is not a medical classification.',style:TextStyle(fontSize:12,color:Colors.black54)))
 ]);
}
class CameraPage extends StatefulWidget{const CameraPage({super.key});@override State<CameraPage> createState()=>_CameraPageState();}
class _CameraPageState extends State<CameraPage> with WidgetsBindingObserver{
 CameraController? camera;Timer? timer;int seconds=120;bool active=false,loading=false;String status='Camera is off. Start only with the person’s agreement; children require guardian consent and supervision.';
 final observations=['Appears comfortable','Responds to familiar voice','Uses gestures or communication','Moves comfortably','Needs a break or support'];final selected=<String>{};
 @override void initState(){super.initState();WidgetsBinding.instance.addObserver(this);}
 // Release the camera when the app leaves the foreground.
 @override void didChangeAppLifecycleState(AppLifecycleState state){if(state!=AppLifecycleState.resumed&&active)stop();}
 Future<void> start()async{
  setState((){loading=true;seconds=120;});
  try{final list=await availableCameras();final fronts=list.where((c)=>c.lensDirection==CameraLensDirection.front);if(fronts.isEmpty)throw Exception('No front camera available.');
   final c=CameraController(fronts.first,ResolutionPreset.medium,enableAudio:false);await c.initialize();if(!mounted){await c.dispose();return;}
   camera=c;setState((){active=true;status='Guided session running. The app does not analyse or classify the person.';});
   timer=Timer.periodic(const Duration(seconds:1),(t){if(seconds<=1){t.cancel();camera?.dispose();camera=null;if(mounted)setState((){seconds=0;active=false;status='Session complete. Review your own observations.';});}else if(mounted){setState(()=>seconds--);}});
  }catch(e){setState(()=>status='Camera unavailable: $e');}finally{if(mounted)setState(()=>loading=false);}
 }
 void stop(){timer?.cancel();camera?.dispose();camera=null;setState((){active=false;status='Session stopped by user.';});}
 @override void dispose(){WidgetsBinding.instance.removeObserver(this);timer?.cancel();camera?.dispose();super.dispose();}
 @override Widget build(BuildContext context)=>Scaffold(appBar:AppBar(title:const Text('Guided camera check-in')),body:ListView(padding:const EdgeInsets.all(17),children:[
  Container(height:225,decoration:BoxDecoration(color:navy,borderRadius:BorderRadius.circular(18)),clipBehavior:Clip.antiAlias,child:active&&camera?.value.isInitialized==true?CameraPreview(camera!):const Center(child:Icon(Icons.videocam_off_outlined,color:Colors.white70,size:55))),
  const SizedBox(height:12),Text(active?'${(seconds~/60).toString().padLeft(2,'0')}:${(seconds%60).toString().padLeft(2,'0')}':'Camera not active',textAlign:TextAlign.center,style:const TextStyle(fontSize:25,fontWeight:FontWeight.w800)),
  Text(status,textAlign:TextAlign.center,style:const TextStyle(color:Colors.black54)),
  const SizedBox(height:12),if(!active)FilledButton(onPressed:loading?null:start,child:Text(loading?'Opening camera…':'Start 2-minute session')),if(active)OutlinedButton(onPressed:stop,child:const Text('Stop camera')),
  const SizedBox(height:16),const Text('After the session, tick what you personally observed',style:TextStyle(fontWeight:FontWeight.bold)),
  ...observations.map((o)=>CheckboxListTile(value:selected.contains(o),onChanged:(v)=>setState(()=>v==true?selected.add(o):selected.remove(o)),title:Text(o),contentPadding:EdgeInsets.zero,controlAffinity:ListTileControlAffinity.leading)),
  const Text('This is not clinical assessment. The app does not record, save, transmit, track eyes, recognize faces or infer a condition.',style:TextStyle(fontSize:12,color:Colors.black54))
 ]));
}
class Assistant extends StatefulWidget{final ApiService api;const Assistant({super.key,required this.api});@override State<Assistant> createState()=>_AssistantState();}
class _AssistantState extends State<Assistant>{
 final input=TextEditingController();final messages=<Map<String,String>>[{'role':'ai','text':'I can explain general neurological and developmental topics and help prepare questions for a clinician. I cannot diagnose or prescribe.'}];bool busy=false;
 Future<void> send()async{final q=input.text.trim();if(q.isEmpty||busy)return;setState((){messages.add({'role':'user','text':q});input.clear();busy=true;});try{final a=await widget.api.chat(q);if(mounted)setState(()=>messages.add({'role':'ai','text':a}));}catch(e){if(mounted)setState(()=>messages.add({'role':'ai','text':e.toString()}));}finally{if(mounted)setState(()=>busy=false);}}
 @override void dispose(){input.dispose();super.dispose();}
 @override Widget build(BuildContext context)=>Column(children:[
  const Padding(padding:EdgeInsets.all(15),child:Text('Caregiver information assistant',style:TextStyle(fontWeight:FontWeight.w800,fontSize:18))),
  Expanded(child:ListView(padding:const EdgeInsets.all(12),children:messages.map((m)=>Align(alignment:m['role']=='user'?Alignment.centerRight:Alignment.centerLeft,child:Container(margin:const EdgeInsets.only(bottom:9),padding:const EdgeInsets.all(13),constraints:const BoxConstraints(maxWidth:310),decoration:BoxDecoration(color:m['role']=='user'?teal.withValues(alpha: .12):Colors.white,borderRadius:BorderRadius.circular(15)),child:Text(m['text']!)))).toList())),
  Padding(padding:const EdgeInsets.all(10),child:Row(children:[Expanded(child:TextField(controller:input,minLines:1,maxLines:3,decoration:const InputDecoration(hintText:'Ask a general question…'))),IconButton.filled(onPressed:busy?null:send,icon:const Icon(Icons.send))])),
  const Padding(padding:EdgeInsets.only(bottom:8),child:Text('Not for emergencies, diagnosis or treatment decisions.',style:TextStyle(fontSize:11,color:Colors.black54)))
 ]);
}
class EntryPage extends StatefulWidget{final ApiService api;const EntryPage({super.key,required this.api});@override State<EntryPage> createState()=>_EntryPageState();}
class _EntryPageState extends State<EntryPage>{
 String area='Communication';int rating=3;final note=TextEditingController();bool busy=false;
 Future<void> save()async{setState(()=>busy=true);try{await widget.api.addProgress(area,rating,note.text.trim());if(mounted)Navigator.pop(context);}catch(e){if(mounted)ScaffoldMessenger.of(context).showSnackBar(SnackBar(content:Text(e.toString())));}finally{if(mounted)setState(()=>busy=false);}}
 @override void dispose(){note.dispose();super.dispose();}
 @override Widget build(BuildContext context)=>Scaffold(appBar:AppBar(title:const Text('Progress check-in')),body:ListView(padding:const EdgeInsets.all(20),children:[
  DropdownButtonFormField<String>(value:area,decoration:const InputDecoration(labelText:'Support area'),items:['Communication','Movement','Learning & attention','Daily living','General wellbeing'].map((v)=>DropdownMenuItem(value:v,child:Text(v))).toList(),onChanged:(v)=>setState(()=>area=v??area)),
  const SizedBox(height:20),Text('Personal rating: $rating / 5',style:const TextStyle(fontWeight:FontWeight.bold)),Slider(value:rating.toDouble(),min:1,max:5,divisions:4,onChanged:(v)=>setState(()=>rating=v.round())),
  const Text('This is a personal check-in, not a clinical score.',style:TextStyle(fontSize:12,color:Colors.black54)),const SizedBox(height:16),
  TextField(controller:note,maxLines:4,decoration:const InputDecoration(hintText:'What did you notice? Avoid names and identifiers.')),
  const SizedBox(height:18),FilledButton(onPressed:busy?null:save,child:Text(busy?'Saving…':'Save check-in'))
 ]));
}
class ProgressPage extends StatefulWidget{final ApiService api;const ProgressPage({super.key,required this.api});@override State<ProgressPage> createState()=>_ProgressPageState();}
class _ProgressPageState extends State<ProgressPage>{
 late Future<List<Map<String,dynamic>>> future;String? report;
 @override void initState(){super.initState();future=widget.api.progress();}
 Future<void> makeReport()async{try{final r=await widget.api.report();if(mounted)setState(()=>report=r);}catch(e){if(mounted)setState(()=>report=e.toString());}}
 @override Widget build(BuildContext context)=>FutureBuilder<List<Map<String,dynamic>>>(future:future,builder:(context,s){
  if(s.connectionState==ConnectionState.waiting)return const Center(child:CircularProgressIndicator());
  if(s.hasError)return Center(child:Padding(padding:const EdgeInsets.all(20),child:Text('Unable to load progress: ${s.error}')));
  final items=s.data??[];
  return ListView(padding:const EdgeInsets.all(17),children:[
   const Text('Your progress journal',style:TextStyle(fontSize:22,fontWeight:FontWeight.w800)),
   Text('${items.length} saved personal check-ins',style:const TextStyle(color:Colors.black54)),
   const SizedBox(height:12),FilledButton.icon(onPressed:makeReport,icon:const Icon(Icons.summarize),label:const Text('Generate account summary')),
   if(report!=null)Card(child:Padding(padding:const EdgeInsets.all(15),child:Text(report!))),
   if(items.isEmpty)const Card(child:Padding(padding:EdgeInsets.all(18),child:Text('No check-ins yet. Add an entry to begin your journal.'))),
   ...items.map((e)=>Card(child:ListTile(leading:CircleAvatar(child:Text(e['rating'].toString())),title:Text(e['area'].toString()),subtitle:Text('${e['note']}\n${e['created_at']}')))),
   const SizedBox(height:10),const Text('The summary describes entries in your account. It does not establish clinical improvement or recommend treatment.',style:TextStyle(fontSize:12,color:Colors.black54))
  ]);
 });
}
class Profile extends StatelessWidget{final String focus;final VoidCallback onSignOut;const Profile({super.key,required this.focus,required this.onSignOut});@override Widget build(BuildContext context)=>ListView(padding:const EdgeInsets.all(20),children:[
 const CircleAvatar(radius:34,child:Icon(Icons.person_outline,size:35)),const SizedBox(height:12),const Center(child:Text('Account & preferences',style:TextStyle(fontSize:21,fontWeight:FontWeight.w800))),
 const SizedBox(height:20),const Text('Current support area',style:TextStyle(fontWeight:FontWeight.bold)),Text(focus),
 const SizedBox(height:20),const Text('Privacy & safety',style:TextStyle(fontWeight:FontWeight.bold)),const Text('Camera use is optional. This prototype does not record or upload video. Progress entries are self-reported observations. Do not enter identifiable child health data.',style:TextStyle(color:Colors.black54,height:1.5)),
 const SizedBox(height:20),OutlinedButton.icon(onPressed:onSignOut,icon:const Icon(Icons.logout),label:const Text('Sign out'))
]);}
