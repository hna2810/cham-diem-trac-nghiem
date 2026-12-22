package vn.hna.phieu;
import android.app.*;
import android.content.*;
import android.content.pm.PackageManager;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.hardware.Camera;
import android.net.Uri;
import android.os.*;
import android.view.*;
import android.widget.*;
import java.io.*;

import java.util.ArrayList;
import java.util.concurrent.*;
import org.json.*;

@SuppressWarnings("deprecation")
public class Main extends Activity implements SurfaceHolder.Callback, Camera.PreviewCallback {
 final int pine=0xff093f40,teal=0xff06786b,muted=0xff51696b,paper=0xfff1f6f5;
 final ExecutorService worker=Executors.newSingleThreadExecutor();
 LinearLayout root,controls;
 TextView status,history,headline;

 SurfaceView view;
 Camera cam;
 String pending="";
 final StableScan series=new StableScan();
 ExamLibrary library;
 boolean locked(){return active||batching||busy;}
 boolean active,busy,batching,paused;
 volatile int epoch;
 int w,h,rotation,samples;
 long last;
 double best;
 byte[] picked;
 Button scan,files,save,again;
 int dp(int n){return Math.round(n*getResources().getDisplayMetrics().density);}
 LinearLayout.LayoutParams lp(int width,int height){return new LinearLayout.LayoutParams(width,height);}
 GradientDrawable round(int color){GradientDrawable g=new GradientDrawable();g.setColor(color);g.setCornerRadius(dp(15));return g;}
 TextView text(String s,int size,int c){
  TextView t=new TextView(this);t.setText(s);t.setTextColor(c);t.setTextSize(size);t.setPadding(0,dp(5),0,dp(5));return t;
 }
 Button button(String s,View.OnClickListener cb){
  Button b=new Button(this);b.setText(s);b.setAllCaps(false);b.setTextSize(15);b.setTextColor(Color.WHITE);
  b.setBackground(round(teal));b.setOnClickListener(cb);b.setPadding(dp(9),dp(6),dp(9),dp(6));return b;
 }
 void add(View v){LinearLayout.LayoutParams p=lp(-1,-2);p.bottomMargin=dp(10);root.addView(v,p);}
 EditText input(String hint){
  EditText e=new EditText(this);e.setSingleLine();e.setTextColor(pine);e.setHint(hint);e.setHintTextColor(muted);
  e.setInputType(2|8192);e.setBackground(round(Color.WHITE));e.setPadding(dp(16),dp(14),dp(16),dp(14));return e;
 }
 public void onCreate(Bundle b){
  super.onCreate(b);
  root=new LinearLayout(this);root.setOrientation(LinearLayout.VERTICAL);root.setBackgroundColor(paper);
  root.setPadding(dp(16),dp(26),dp(16),dp(16));
  root.setOnApplyWindowInsetsListener((v,i)->{v.setPadding(dp(16),Math.max(dp(10),i.getSystemWindowInsetTop()),dp(16),Math.max(dp(12),i.getSystemWindowInsetBottom()));return i;});
  setContentView(root);library=new ExamLibrary(this);home();
 }
 SharedPreferences db;
 String key;
  JSONObject draft;
 byte[] draftPhoto;
 Reader draftReader;
 File marked(int i){return new File(library.dir(),"marked-"+i+".jpg");}
 void ensureMarked(int i)throws IOException{
  String answers=row(i).substring(9,105);
  if(marked(i).length()>0&&(key+answers).equals(db.getString("stamp"+i,"")))return;
  if(!photo(i).exists()){
   if(marked(i).exists())throw new IOException("Thiếu ảnh gốc để cập nhật");
   return;
  }
  Reader r=decode(java.nio.file.Files.readAllBytes(photo(i).toPath()));
  Marked.write(marked(i),r,key,answers);
  db.edit().putString("stamp"+i,key+answers).apply();
 }
 File photo(int i){return new File(library.dir(),"sheet-"+i+".jpg");}
 void clearSession(){
  for(int i=1;i<=count();i++)if(marked(i).exists()&&!marked(i).delete()){status.setText("Không xóa được ảnh đã chấm");return;}
  for(int i=1;i<=count();i++)if(nameFile(i).exists()&&!nameFile(i).delete()){status.setText("Không xóa được ảnh tên");return;}
  for(int i=1;i<=count();i++)if(photo(i).exists()&&!photo(i).delete()){
   status.setText("Không xóa được ảnh "+i);return;
  }
  draftPhoto=null;draft=null;if(library.forget())home();else status.setText("Không xóa được đề");
 }
 void home(){
  db=library.data(library.id);
  key=db.getString("key","");
  if(key.isEmpty())setup();else showResults();
 }
 EditText field(LinearLayout group,String title,String value){
  group.addView(text(title,14,muted));
  EditText e=input("");e.setInputType(1|android.text.InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
  e.setText(value);group.addView(e,lp(-1,-2));return e;
 }
 void chooseExam(){
  if(locked())return;
  java.util.List<String> ids=library.ids();
  String[] titles=new String[ids.size()+1];titles[0]="+ Tạo đề mới";
  for(int i=0;i<ids.size();i++)titles[i+1]=library.label(ids.get(i));
  new AlertDialog.Builder(this).setTitle("Đề đã lưu").setItems(titles,(dialog,i)->{
   if(i==0)library.create();else library.select(ids.get(i-1));home();
  }).show();
 }
 void setup(){
  root.removeAllViews();
  add(text("CHẤM PHIẾU     •     NGOẠI TUYẾN",13,teal));
  TextView title=text("Tạo đề mới",30,pine);title.setTypeface(Typeface.DEFAULT_BOLD);add(title);
  add(text("Mỗi đề có đáp án, bảng điểm và ảnh bài làm riêng.",16,muted));
  add(button("Chụp phiếu đáp án",v->captureKey()));
  Button manual=button("Nhập theo bảng",v->{if(!busy)edit(-1);});manual.setBackground(round(pine));add(manual);
  add(button("Chọn ảnh đáp án từ máy",v->pickKey()));
  if(!library.ids().isEmpty())add(button("‹ Chọn đề đã lưu",v->chooseExam()));
  status=text("Dùng phiếu đã tô, chưa có dấu chấm màu. Đặt đủ bốn góc trong khung.",15,muted);add(status);
 }
 boolean keyCamera;
 void pickKey(){
  if(!busy)startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT).setType("image/*"),8);
 }
 void captureKey(){
  if(busy)return;
  keyCamera=true;dashboard(new JSONObject());
  headline.setText("Chụp phiếu đáp án");controls.setVisibility(View.GONE);
  footer.setText("Hủy và quay lại");footer.setOnClickListener(v->exitKey());
  status.setText("Giữ yên để tự nhận diện");start();
 }
 void exitKey(){stop();keyCamera=false;home();}
 File nameFile(int i){return new File(library.dir(),"name-"+i+".png");}
 byte[] draftName;
 byte[] nameBytes(Reader r)throws IOException{
  Bitmap b=Bitmap.createBitmap(r.paper,Reader.NAME_Y*Reader.W+Reader.NAME_X,Reader.W,Reader.NAME_W,Reader.NAME_H,Bitmap.Config.ARGB_8888);
  ByteArrayOutputStream out=new ByteArrayOutputStream();
  try{if(!b.compress(Bitmap.CompressFormat.PNG,100,out))throw new IOException();return out.toByteArray();}
  finally{b.recycle();}
 }
 void storeName(int i,byte[] bytes)throws IOException{
  try(FileOutputStream out=new FileOutputStream(nameFile(i))){out.write(bytes);}
 }
 void restoreNames(){
  for(int i=1;i<=count();i++)if(nameFile(i).length()==0&&photo(i).exists()){
   try{storeName(i,nameBytes(decode(java.nio.file.Files.readAllBytes(photo(i).toPath()))));}catch(Exception ignored){}
  }
 }
 ImageView nameImage(int i){
  ImageView iv=new ImageView(this);iv.setAdjustViewBounds(true);iv.setScaleType(ImageView.ScaleType.FIT_START);
  iv.setImageBitmap(BitmapFactory.decodeFile(nameFile(i).getPath()));iv.setContentDescription("Họ tên trên phiếu "+i);return iv;
 }
 TextView footer;
 ListView results;

 void updateList(){
  final int n=count();
  results.setAdapter(new BaseAdapter(){
   public int getCount(){return n;}
   public Object getItem(int p){return row(n-p);}
   public long getItemId(int p){return n-p;}
   public View getView(int p,View recycled,ViewGroup parent){
    int i=n-p;String r=row(i);
    LinearLayout card=new LinearLayout(Main.this);card.setOrientation(LinearLayout.VERTICAL);card.setBackground(round(Color.WHITE));card.setPadding(dp(12),dp(8),dp(12),dp(10));
    LinearLayout line=new LinearLayout(Main.this);line.setGravity(Gravity.CENTER_VERTICAL);card.addView(line);
    if(nameFile(i).length()>0)line.addView(nameImage(i),new LinearLayout.LayoutParams(0,dp(60),1));
    else line.addView(text("Bài "+i,17,pine),new LinearLayout.LayoutParams(0,-2,1));
    TextView score=text(Grade.score(key,r.substring(9,105)),24,teal);score.setTypeface(Typeface.DEFAULT_BOLD);line.addView(score);
    card.addView(text("#"+i+"    SBD "+r.substring(0,6)+"    •    Đề "+r.substring(6,9)+"    •    "+Grade.errors(key,r.substring(9,105)).size()+" lỗi",14,muted));
    if(r.length()>106)card.addView(text("⚠ "+r.substring(106),13,0xff984212));
    return card;
   }
  });
  results.setOnItemClickListener((parent,view,pos,id)->{if(!batching&&!active&&!busy)edit((int)id);});
 }
 void edit(int index){
  edit(index,index<0?key:row(index).substring(0,105));
 }
 void edit(int index,String raw){
  boolean isKey=index<0;
  String detected=isKey&&raw.length()==105?raw.substring(6,9):"";
  if(isKey&&raw.length()==105)raw=raw.substring(9);
  String s=isKey?Grade.pad(raw,96):raw.substring(9);
  Dialog dialog=new Dialog(this,android.R.style.Theme_Material_Light_NoActionBar);
  LinearLayout wrap=new LinearLayout(this);wrap.setOrientation(LinearLayout.VERTICAL);wrap.setBackgroundColor(paper);wrap.setPadding(dp(14),dp(18),dp(14),dp(12));
  wrap.setOnApplyWindowInsetsListener((v,i)->{v.setPadding(dp(14),Math.max(dp(12),i.getSystemWindowInsetTop()),dp(14),Math.max(dp(12),i.getSystemWindowInsetBottom()));return i;});
  TextView title=text(isKey?"Bảng đáp án":"Kiểm tra bài "+index,24,pine);title.setTypeface(Typeface.DEFAULT_BOLD);wrap.addView(title);
  ScrollView scroll=new ScrollView(this);wrap.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
  LinearLayout g=new LinearLayout(this);g.setOrientation(LinearLayout.VERTICAL);scroll.addView(g);
  EditText examTitle=isKey?field(g,"Tên đề",library.title(library.id)):null;
  EditText requiredCode=isKey?field(g,"Mã đề · 3 số hoặc trống để nhận mọi mã",library.editingNew()&&detected.matches("[0-9]{3}")?detected:library.code()):null;
  if(isKey)g.addView(text("Bỏ trống câu không dùng. Dấu ! hoặc ? là ô tô nhiều, cần chọn lại.",14,muted));
  if(!isKey){
   if(nameFile(index).length()>0)g.addView(nameImage(index),lp(-1,dp(78)));
   g.addView(button("Xem ảnh đã chấm",v->Album.show(this,index)));
   g.addView(text("Bài làm → Đáp án\n"+Grade.errorText(key,s),15,0xffa33220));
   if(photo(index).exists()){
    TextView link=text("Xem ảnh gốc",15,teal);g.addView(link);
    link.setOnClickListener(v->{ImageView img=new ImageView(this);img.setAdjustViewBounds(true);img.setImageBitmap(BitmapFactory.decodeFile(photo(index).getPath()));new AlertDialog.Builder(this).setView(img).setPositiveButton("Đóng",null).show();});
   }
   if(row(index).length()>106)g.addView(text(row(index).substring(106),14,0xff984212));
  }
  EditText id=isKey?null:field(g,"SBD · 6 số",raw.substring(0,6));
  EditText exam=isKey?null:field(g,"Mã đề · 3 số",raw.substring(6,9));
  AnswerGrid grid=new AnswerGrid(this,s);
  if(isKey){View tabs=grid.getChildAt(0);grid.removeView(tabs);wrap.addView(tabs,1);}
  g.addView(grid);
  TextView error=text("",14,0xffad3922);wrap.addView(error);
  LinearLayout actions=new LinearLayout(this);wrap.addView(actions);
  Button cancel=button("Hủy",v->dialog.dismiss());cancel.setBackground(round(pine));actions.addView(cancel,new LinearLayout.LayoutParams(0,-2,1));actions.addView(new View(this),lp(dp(8),1));
  Button confirm=button(isKey?"Lưu đáp án":"Lưu bài",null);actions.addView(confirm,new LinearLayout.LayoutParams(0,-2,2));
  dialog.setContentView(wrap);dialog.getWindow().setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);dialog.show();
  confirm.setOnClickListener(v->{
   try{
    String val=grid.value(isKey);
    if(isKey){
     String name=examTitle.getText().toString().trim(),code=requiredCode.getText().toString().trim();
     library.validate(name,code);
     if(count()>0&&!key.equals(val)){
      new AlertDialog.Builder(this).setTitle("Cập nhật đáp án?").setMessage("Ứng dụng sẽ tính lại điểm của "+count()+" bài đã lưu.").setNegativeButton("Quay lại",null).setPositiveButton("Tính lại",(z,k)->{if(library.save(name,code,val)){dialog.dismiss();home();}else error.setText("Không lưu được đáp án");}).show();return;
     }
     if(!library.save(name,code,val))throw new IOException();
    }else{
     String no=id.getText().toString(),ma=exam.getText().toString();
     if(!no.matches("[0-9_*]{6}")||!ma.matches("[0-9_*]{3}"))throw new IllegalArgumentException("Kiểm tra SBD và mã đề");
     Grade.requireCode(library.code(),no+ma);checkDuplicate(no,index);
     if(!db.edit().putString("r"+index,no+ma+val+"|"+((no+ma+val).contains("*")?"Ô tô nhiều":(no+ma).contains("_")?"Thiếu SBD hoặc mã đề":"")).commit())throw new IOException();
    }
    dialog.dismiss();home();
   }catch(Exception e){error.setText(e.getMessage()==null?"Không lưu được":e.getMessage());}
  });
 }
 int count(){return db.getInt("n",0);}
 String row(int i){return db.getString("r"+i,"");}
 String label(String s){return "SBD "+s.substring(0,6)+" · Đề "+s.substring(6,9)+" · "+Grade.score(key,s.substring(9,105))+" điểm";}
 void checkDuplicate(String id,int except){
  if(id.matches("[0-9]{6}"))for(int i=1;i<=count();i++)if(i!=except&&row(i).startsWith(id))throw new IllegalArgumentException("Trùng SBD "+id);
 }
 void showResults(){
  dashboard(new JSONObject());
  headline.setText(library.label(library.id));
  updateList();
  if(!busy&&count()>0&&!db.getBoolean("namesReady",false)){
   busy=true;scan.setEnabled(false);files.setEnabled(false);status.setText("Đang lấy ảnh tên từ bài đã lưu…");
   worker.execute(()->{restoreNames();db.edit().putBoolean("namesReady",true).apply();runOnUiThread(()->{busy=false;scan.setEnabled(true);files.setEnabled(true);updateList();status.setText("Chạm từng bài để kiểm tra");});});
  }
 }
 void menu(){
  if(active||batching||busy)return;
  new AlertDialog.Builder(this).setItems(new String[]{"Xem và sửa bài","Xuất Excel kèm ảnh phiếu","Sửa bảng đáp án","Chụp lại đáp án","Chọn ảnh đáp án","Xuất CSV không ảnh","Xóa đề đang chọn và các bài của đề này"},(d,i)->{
   if(i==0){
    String[] list=new String[count()];
    for(int j=0;j<list.length;j++)list[j]=(j+1)+". "+label(row(j+1));
    new AlertDialog.Builder(this).setTitle("Chọn bài").setItems(list,(z,k)->edit(k+1)).show();
   }else if(i==1){
    requestExcel();
   }
   else if(i==2)edit(-1);
   else if(i==3)captureKey();
   else if(i==4)pickKey();
   else if(i==5)pickCsv();
   else new AlertDialog.Builder(this).setMessage("Xóa "+library.title(library.id)+" và toàn bộ "+count()+" bài của đề này? Hãy xuất Excel trước khi xóa.").setNegativeButton("Hủy",null).setPositiveButton("Xóa",(z,k)->{clearSession();}).show();
  }).show();
 }
 void requestExcel(){
    int flagged=0;
    for(int j=1;j<=count();j++)if(row(j).length()>106)flagged++;
    if(count()==0){status.setText("Chưa có bài để xuất");return;}
    if(flagged==0)pickExport();
    else new AlertDialog.Builder(this).setMessage("Còn "+flagged+" bài có cảnh báo. Hãy xem lại trước khi công bố điểm.").setPositiveButton("Xuất kèm cảnh báo",(z,k)->pickExport()).setNegativeButton("Quay lại",null).show();
   }
 void pickExport(){startActivityForResult(new Intent(Intent.ACTION_CREATE_DOCUMENT).setType("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet").putExtra(Intent.EXTRA_TITLE,"Bang-diem-"+library.title(library.id).replaceAll("[^\\p{L}0-9 -]","_")+(library.code().isEmpty()?"":"-"+library.code())+".xlsx"),10);}
 void excel(Uri uri){
  busy=true;scan.setEnabled(false);files.setEnabled(false);status.setText("Đang tạo bảng điểm Excel…");
  worker.execute(()->{
   String msg="Đã xuất Excel kèm ảnh phiếu và lỗi sai";
   try{
    restoreNames();ArrayList<String> rows=new ArrayList<>();int missing=0;
    for(int i=1;i<=count();i++){ensureMarked(i);rows.add(row(i));if(nameFile(i).length()==0||marked(i).length()==0)missing++;}
    try(OutputStream out=getContentResolver().openOutputStream(uri,"wt")){Workbook.write(out,key,rows,library.dir(),library.title(library.id));}
    if(missing>0)msg="Đã xuất Excel • "+missing+" bài thiếu ảnh";
   }catch(Exception e){msg="Không ghi được Excel. Kiểm tra nơi lưu.";}
   String done=msg;runOnUiThread(()->{busy=false;scan.setEnabled(true);files.setEnabled(true);status.setText(done);});
  });
 }
 void pickCsv(){startActivityForResult(new Intent(Intent.ACTION_CREATE_DOCUMENT).setType("text/csv").putExtra(Intent.EXTRA_TITLE,"bang_diem.csv"),9);}
 void export(Uri uri){
  try(Writer w=new OutputStreamWriter(getContentResolver().openOutputStream(uri,"wt"),"UTF-8")){
   w.write("\ufeffSTT,SBD,Mã đề,Điểm,Phần I,Phần II,Phần III,Cảnh báo\r\n");
   for(int i=1;i<=count();i++){
    String r=row(i),s=r.substring(9,105);
    w.write(i+","+r.substring(0,6)+","+r.substring(6,9)+","+Grade.score(key,s)+","+s.substring(0,40)+","+Grade.part(s,40,72)+",\""+Grade.part(s,72,96)+"\",\""+r.substring(106)+"\"\r\n");
   }
  }catch(Exception e){status.setText("Không ghi được CSV");return;}
  status.setText("Đã xuất "+count()+" bài");
 }
 Reader decode(byte[] data){
  Bitmap b=BitmapFactory.decodeByteArray(data,0,data.length);
  if(b==null)throw new IllegalArgumentException("Ảnh không hợp lệ");
  int w=b.getWidth(),h=b.getHeight();int[] pixels=new int[w*h];
  b.getPixels(pixels,0,w,0,0,w,h);b.recycle();return new Reader(pixels,w,h);
 }
 JSONObject post(String mode,byte[] data,String token)throws Exception{
  try{
   if(mode.equals("save")){
    if(draft==null||!token.equals(draft.getString("token")))throw new IllegalArgumentException("Hãy quét lại");
   }else{
    Reader r=decode(data);String s=r.result;Grade.requireCode(library.code(),s);
    checkDuplicate(s.substring(0,6),0);
    draftPhoto=data;draftName=nameBytes(r);draftReader=r;
    JSONArray flags=new JSONArray();
    if(!s.substring(0,6).matches("[0-9]{6}"))flags.put("Kiểm tra SBD");
    if(!r.flags.isEmpty())flags.put(r.flags);if(!s.substring(6,9).matches("[0-9]{3}"))flags.put("Kiểm tra mã đề");
    if(s.contains("*"))flags.put("Có ô tô nhiều");
    StringBuilder missing=new StringBuilder();
    for(int i=0;i<72;i++)if(key.charAt(i)!='_'&&s.charAt(9+i)=='_'){
     missing.append(i<40?"I."+(i+1):"II."+(1+(i-40)/4)+(char)('a'+(i-40)%4)).append(' ');
    }
    for(int i=72;i<96;i+=4)if(!key.substring(i,i+4).equals("____")&&s.substring(i+9,i+13).equals("____"))
     missing.append("III.").append(1+(i-72)/4).append(' ');
    if(missing.length()>0)flags.put("Chưa tô "+missing);
    draft=new JSONObject().put("label",label(s)).put("token",s).put("flags",flags).put("review",flags.length()>0);
    if(mode.equals("scan"))return draft;
   }
   if(!library.dir().isDirectory()&&!library.dir().mkdirs())throw new IOException();
   int n=count()+1;storeName(n,draftName);
   try(FileOutputStream out=new FileOutputStream(photo(n))){out.write(draftPhoto);}
   String answers=draft.getString("token").substring(9);
   Marked.write(marked(n),draftReader,key,answers);
   if(!db.edit().putString("stamp"+n,key+answers).putInt("n",n).putString("r"+n,draft.getString("token")+"|"+draft.getJSONArray("flags").join(" • ").replace("\"","")).commit())throw new IOException();
   JSONObject result=draft;draft=null;draftPhoto=null;draftName=null;draftReader=null;return result.put("saved",true).put("count",n);
  }catch(IllegalArgumentException e){return new JSONObject().put("error",e.getMessage());}
 }
 void dashboard(JSONObject o){
  root.removeAllViews();
  headline=text("Chấm phiếu   ·   "+o.optInt("count")+" bài đã lưu",20,pine);headline.setTypeface(Typeface.DEFAULT_BOLD);add(headline);
  if(!keyCamera){
   headline.setMaxLines(2);
   LinearLayout nav=new LinearLayout(this);
   Button change=button("Đổi / tạo đề",v->chooseExam());change.setBackground(round(pine));
   nav.addView(change,new LinearLayout.LayoutParams(0,-2,1));nav.addView(new View(this),lp(dp(8),1));
   nav.addView(button("Ảnh đã chấm",v->{if(!locked()){if(count()>0)Album.show(this,count());else status.setText("Chưa có ảnh của đề này");}}),new LinearLayout.LayoutParams(0,-2,1));add(nav);
  }
  controls=new LinearLayout(this);
  scan=button("Quét tự động",v->{if(active)stop();else if(!busy)start();});
  files=button("Chọn nhiều ảnh",v->{if(busy)return;stop();Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT);i.addCategory(Intent.CATEGORY_OPENABLE);i.setType("image/*");i.putExtra(Intent.EXTRA_ALLOW_MULTIPLE,true);startActivityForResult(i,7);});
  files.setBackground(round(pine));
  controls.addView(scan,new LinearLayout.LayoutParams(0,-2,1));controls.addView(new View(this),lp(dp(8),1));controls.addView(files,new LinearLayout.LayoutParams(0,-2,1));add(controls);
  status=text("Chạm từng bài để xem lỗi hoặc sửa kết quả",15,teal);status.setMaxLines(4);add(status);
  FrameLayout box=new FrameLayout(this);box.setBackground(round(paper));root.addView(box,new LinearLayout.LayoutParams(-1,0,1));
  view=new SurfaceView(this);view.getHolder().addCallback(this);view.setVisibility(View.GONE);box.addView(view,new FrameLayout.LayoutParams(-1,-1,Gravity.CENTER));
  LinearLayout log=new LinearLayout(this);log.setOrientation(LinearLayout.VERTICAL);
  history=text("",14,muted);history.setMaxLines(3);history.setTag(log);history.setVisibility(View.GONE);log.addView(history);
  results=new ListView(this);results.setDivider(new android.graphics.drawable.ColorDrawable(paper));results.setDividerHeight(dp(9));log.addView(results,new LinearLayout.LayoutParams(-1,0,1));
  TextView empty=text("Chưa có bài nào\n\nQuét phiếu hoặc chọn ảnh để bắt đầu.\nẢnh họ tên sẽ hiện cạnh điểm.",16,muted);empty.setGravity(Gravity.CENTER);log.addView(empty,lp(-1,-1));results.setEmptyView(empty);box.addView(log);
  save=button("Xác nhận lưu",v->{if(!busy)submit(new byte[0],"save",pending);});add(save);save.setVisibility(View.GONE);
  again=button("Quét lại",v->{if(!busy)reset();});add(again);again.setVisibility(View.GONE);
  footer=text("Đáp án    •    Excel    •    Tùy chọn",15,teal);footer.setGravity(Gravity.CENTER);footer.setOnClickListener(v->menu());footer.setMinHeight(dp(48));root.addView(footer);
  if(!keyCamera){
   footer.setText("Đáp án và tùy chọn");
   root.removeView(footer);
   LinearLayout bar=new LinearLayout(this);bar.setGravity(Gravity.CENTER_VERTICAL);
   bar.addView(footer,new LinearLayout.LayoutParams(0,-2,1));
   Button xlsx=button("Xuất Excel",v->{if(!busy&&!active&&!batching)requestExcel();});
   bar.addView(xlsx,new LinearLayout.LayoutParams(0,-2,1));
   root.addView(bar,lp(-1,-2));bar.setPadding(0,dp(8),0,0);
  }
 }
 void discardDraft(){draft=null;draftPhoto=null;draftName=null;draftReader=null;}
 void reset(){discardDraft();paused=false;series.reset();pending="";samples=0;best=0;picked=null;save.setVisibility(View.GONE);again.setVisibility(View.GONE);status.setText("Đặt trọn phiếu vào khung và giữ yên 4 giây");}
 void start(){
  if(checkSelfPermission("android.permission.CAMERA")!=PackageManager.PERMISSION_GRANTED){requestPermissions(new String[]{"android.permission.CAMERA"},4);return;}
  active=true;epoch++;reset();scan.setText("Dừng quét");((View)history.getTag()).setVisibility(View.GONE);view.setVisibility(View.VISIBLE);
  if(view.getHolder().getSurface().isValid())open();
 }
 public void onRequestPermissionsResult(int n,String[] p,int[] g){super.onRequestPermissionsResult(n,p,g);if(n==4&&g.length>0&&g[0]==0)start();else {if(keyCamera)exitKey();status.setText("Cần quyền camera để quét. Bạn vẫn có thể chọn ảnh.");}}
 void stop(){
  active=false;epoch++;if(!busy)discardDraft();series.reset();release();scan.setText("Quét tự động");view.setVisibility(View.GONE);((View)history.getTag()).setVisibility(View.VISIBLE);
  save.setVisibility(View.GONE);again.setVisibility(View.GONE);status.setText("Sẵn sàng");
 }
 void release(){if(cam!=null){cam.setPreviewCallback(null);cam.stopPreview();cam.release();cam=null;}}
 public void surfaceCreated(SurfaceHolder h){if(active)open();}
 public void surfaceDestroyed(SurfaceHolder h){release();}
 public void surfaceChanged(SurfaceHolder s,int f,int width,int height){}
 void open(){
  if(cam!=null||!active)return;
  try{
   Camera.CameraInfo info=new Camera.CameraInfo();int id=0;
   for(;id<Camera.getNumberOfCameras();id++){Camera.getCameraInfo(id,info);if(info.facing==Camera.CameraInfo.CAMERA_FACING_BACK)break;}
   cam=Camera.open(id);
   rotation=(info.orientation-90*getWindowManager().getDefaultDisplay().getRotation()+360)%360;
   cam.setDisplayOrientation(rotation);
   Camera.Parameters p=cam.getParameters();Camera.Size chosen=null;double min=Double.MAX_VALUE;
   for(Camera.Size s:p.getSupportedPreviewSizes()){
    double cost=Math.abs(s.width-1920)+Math.abs(s.height-1080);
    if(cost<min){chosen=s;min=cost;}
   }
   w=chosen.width;h=chosen.height;p.setPreviewSize(w,h);p.setPreviewFormat(ImageFormat.NV21);
   if(p.getSupportedFocusModes().contains("continuous-picture"))p.setFocusMode("continuous-picture");
   cam.setParameters(p);cam.setPreviewDisplay(view.getHolder());
   FrameLayout box=(FrameLayout)view.getParent();float ratio=rotation%180==0?(float)w/h:(float)h/w;
   int vw=Math.min(box.getWidth(),Math.round(box.getHeight()*ratio));
   if(vw>0)view.setLayoutParams(new FrameLayout.LayoutParams(vw,Math.round(vw/ratio),Gravity.CENTER));
   cam.setPreviewCallback(this);cam.startPreview();
  }catch(Exception e){if(keyCamera)exitKey();else stop();status.setText("Không mở được camera sau. Hãy thử chọn ảnh.");}
 }
 public void onPreviewFrame(byte[] a,Camera c){
  long now=SystemClock.elapsedRealtime();
  if(!active||c!=cam||busy||paused||now-last<125||a==null)return;
  last=now;
  double sum=0,lap=0;int count=0;
  for(int y=h/8;y<h*7/8;y+=5)for(int x=w/8;x<w*7/8;x+=5){
   int k=y*w+x,v=a[k]&255,l=4*v-(a[k-1]&255)-(a[k+1]&255)-(a[k-w]&255)-(a[k+w]&255);
   sum+=v;lap+=l*l;count++;
  }
  double light=sum/count,sharp=lap/count;
  if(light<55||light>248||sharp<9){
   samples=0;best=0;picked=null;series.reset();status.setText(light<55?"Cần thêm ánh sáng":light>248?"Tránh lóa sáng":"Giữ yên để camera lấy nét");return;
  }
  if(sharp>best){best=sharp;picked=a.clone();}
  if(++samples<3)return;
  byte[] data=picked;double sharpness=best;picked=null;samples=0;best=0;
  readFrame(data,sharpness,now);
 }
 byte[] jpeg(byte[] data,int width,int height)throws Exception{
  ByteArrayOutputStream out=new ByteArrayOutputStream();
  if(!new YuvImage(data,ImageFormat.NV21,width,height,null).compressToJpeg(new Rect(0,0,width,height),93,out))throw new IOException();
  return out.toByteArray();
 }
 void readFrame(byte[] data,double sharpness,long now){
  int gen=epoch,width=w,height=h;boolean forKey=keyCamera;busy=true;
  worker.execute(()->{
   try{
    byte[] image=jpeg(data,width,height);
    Reader r=decode(image);String raw=r.result;
    if(forKey&&raw.substring(9).matches("_+"))throw new IllegalArgumentException("Chưa thấy đáp án đã tô");
    if(!forKey){Grade.requireCode(library.code(),raw);checkDuplicate(raw.substring(0,6),0);}
    int doubts=r.flags.isEmpty()?0:r.flags.trim().split("\\s+").length;
    runOnUiThread(()->{
     busy=false;if(gen!=epoch)return;
     byte[] selected=series.add(raw,image,doubts,sharpness,now);
     if(selected==null){
      status.setText("Giữ yên • Đang chọn ảnh rõ nhất • "+series.remaining(now)+" giây");return;
     }
     series.reset();
     if(forKey){exitKey();edit(-1,raw);return;}
     submit(selected,"scan",raw);
    });
   }catch(Exception e){runOnUiThread(()->{
    busy=false;if(gen!=epoch)return;series.reset();
    status.setText(e instanceof IllegalArgumentException?e.getMessage():"Đặt đủ bốn góc phiếu trong khung");
   });}
  });
 }
 void submit(byte[] data,String mode,String token){
  if(busy||!active)return;busy=true;int gen=epoch;
  status.setText(mode.equals("save")?"Đang lưu ảnh đã chấm…":"Đang kiểm tra phiếu…");
  worker.execute(()->{
   try{
    JSONObject o=post(mode,data,token);
    runOnUiThread(()->{
     busy=false;
     if(gen!=epoch){discardDraft();if(o.optBoolean("saved"))record(o);return;}
     if(o.has("error")){status.setText(o.optString("error"));return;}
     if(o.optBoolean("saved")){
      record(o);pending="";paused=false;save.setVisibility(View.GONE);again.setVisibility(View.GONE);
      status.setText("✓ "+o.optString("label")+"\nĐã lưu • Đổi phiếu tiếp theo");
      ((Vibrator)getSystemService(VIBRATOR_SERVICE)).vibrate(VibrationEffect.createOneShot(90,-1));
      last=SystemClock.elapsedRealtime()+1550;
      if(!o.optString("label").matches("SBD [0-9]{6} .*")){paused=true;again.setText("Đã đổi phiếu • Quét tiếp");again.setVisibility(View.VISIBLE);}
      return;
     }
     pending=o.optString("token");paused=true;
     if(!o.optBoolean("review")){submit(new byte[0],"save",pending);return;}
     status.setText(o.optString("label")+"\nCần kiểm tra  •  "+o.optJSONArray("flags").optString(0));
     JSONArray warnings=o.optJSONArray("flags");StringBuilder msg=new StringBuilder();
     for(int n=0;n<warnings.length();n++)msg.append("• ").append(warnings.optString(n)).append("\n");
     new AlertDialog.Builder(this).setTitle(o.optString("label")).setMessage(msg.toString()).setNegativeButton("Quét lại",(dialog,id)->{if(gen==epoch)reset();}).setPositiveButton("Xác nhận lưu",(dialog,id)->{if(active&&gen==epoch)submit(new byte[0],"save",pending);}).show();
     save.setVisibility(View.VISIBLE);again.setText("Quét lại");again.setVisibility(View.VISIBLE);
    });
   }catch(Exception e){runOnUiThread(()->{
    busy=false;if(gen!=epoch)return;
    status.setText("Không đọc hoặc lưu được phiếu. Kiểm tra dung lượng và thử lại.");
    paused=true;again.setVisibility(View.VISIBLE);again.setText("Quét lại");
   });}
  });
 }
 void record(JSONObject o){
  headline.setText(library.label(library.id));
  updateList();
 }
 void prepend(String s){history.setVisibility(View.VISIBLE);String old=history.getText().toString();history.setText(s+"\n\n"+old.substring(0,Math.min(12000,old.length())));}
 byte[] read(Uri u)throws Exception{
  BitmapFactory.Options opt=new BitmapFactory.Options();opt.inJustDecodeBounds=true;
  try(InputStream in=getContentResolver().openInputStream(u)){BitmapFactory.decodeStream(in,null,opt);}
  if(opt.outWidth<=0)throw new IOException();
  opt.inSampleSize=1;while(Math.max(opt.outWidth,opt.outHeight)/opt.inSampleSize>2400)opt.inSampleSize*=2;
  opt.inJustDecodeBounds=false;
  try(InputStream in=getContentResolver().openInputStream(u)){
   Bitmap b=BitmapFactory.decodeStream(in,null,opt);if(b==null)throw new IOException();
   ByteArrayOutputStream out=new ByteArrayOutputStream();b.compress(Bitmap.CompressFormat.JPEG,94,out);b.recycle();return out.toByteArray();
  }
 }
 protected void onActivityResult(int n,int result,Intent data){
  super.onActivityResult(n,result,data);
  if(result==RESULT_OK&&data!=null&&data.getData()!=null){
   if(n==10){excel(data.getData());return;}
   if(n==9){export(data.getData());return;}
   if(n==8){
    status.setText("Đang đọc đáp án…");busy=true;if(!key.isEmpty()){scan.setEnabled(false);files.setEnabled(false);}
    worker.execute(()->{
     try{String s=decode(read(data.getData())).result;
      runOnUiThread(()->{busy=false;if(!key.isEmpty())home();status.setText("Kiểm tra kỹ đáp án trước khi lưu");edit(-1,s);});
     }catch(Exception e){runOnUiThread(()->{busy=false;if(!key.isEmpty())home();status.setText(e instanceof IllegalArgumentException?e.getMessage():"Không đọc được ảnh. Thử lại hoặc nhập tay.");});}
    });return;
   }
  }if(n!=7||result!=RESULT_OK||data==null)return;
  ArrayList<Uri> list=new ArrayList<>();ClipData clips=data.getClipData();
  if(clips!=null){for(int i=0;i<clips.getItemCount();i++)list.add(clips.getItemAt(i).getUri());}
  else if(data.getData()!=null)list.add(data.getData());
  history.setText("");history.setVisibility(View.GONE);batching=true;scan.setEnabled(false);files.setEnabled(false);
  worker.execute(()->{
   int ok=0,review=0;
   for(int j=0;j<list.size()&&!isDestroyed();j++){
    int i=j+1;runOnUiThread(()->status.setText("Đang chấm "+i+" / "+list.size()+" • Giữ ứng dụng mở"));
    try{JSONObject o=post("batch",read(list.get(j)),"");
     if(o.optBoolean("saved")){ok++;if(o.optJSONArray("flags").length()>0)review++;runOnUiThread(()->record(o));}
     else runOnUiThread(()->prepend("Ảnh "+i+" • "+o.optString("error")));
    }catch(Exception e){runOnUiThread(()->prepend("Ảnh "+i+" • Lỗi đọc hoặc lưu ảnh"));}
   }
   String done="Đã lưu "+ok+"/"+list.size()+"  •  "+review+" cần xem lại  •  "+(list.size()-ok)+" bỏ qua";
   runOnUiThread(()->{batching=false;scan.setEnabled(true);files.setEnabled(true);status.setText(done);});
  });
 }
 public void onBackPressed(){if(keyCamera){exitKey();return;}if(batching||busy)return;if(active)stop();else if(key.isEmpty()&&!library.ids().isEmpty()){library.cancel();home();}else super.onBackPressed();}
 protected void onPause(){if(keyCamera&&active)exitKey();else if(active)stop();super.onPause();}
 protected void onDestroy(){worker.shutdownNow();super.onDestroy();}
}
