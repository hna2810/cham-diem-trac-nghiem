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
import java.net.*;
import java.util.ArrayList;
import java.util.concurrent.*;
import org.json.*;

@SuppressWarnings("deprecation")
public class Main extends Activity implements SurfaceHolder.Callback, Camera.PreviewCallback {
 final int pine=0xff093f40,teal=0xff06786b,muted=0xff51696b,paper=0xfff1f6f5;
 final ExecutorService worker=Executors.newSingleThreadExecutor();
 LinearLayout root,controls;
 TextView status,history,headline;
 EditText ip,pin;
 SurfaceView view;
 Camera cam;
 String host,code,prior="",pending="";
 boolean active,busy,batching,connected,paused;
 int epoch,w,h,rotation,samples;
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
  setContentView(root);home();
 }
 void home(){
  connected=false;root.removeAllViews();
  ScrollView scroll=new ScrollView(this);LinearLayout outer=root;root=new LinearLayout(this);root.setOrientation(LinearLayout.VERTICAL);
  scroll.addView(root);outer.addView(scroll,lp(-1,-1));
  add(text("CHẤM PHIẾU    /    ANDROID",13,teal));
  TextView title=text("Kết nối máy tính",28,pine);title.setTypeface(Typeface.DEFAULT_BOLD);add(title);
  add(text("Mở CHAM_ANDROID.bat trên máy tính. Kết nối điện thoại với cùng Wi-Fi riêng, rồi nhập thông tin trên màn hình máy tính.",16,muted));
  ip=input("IP máy tính");ip.setInputType(1|16);ip.setText(getPreferences(0).getString("ip",""));add(ip);
  pin=input("Mã kết nối 8 số");pin.setInputType(2|16);add(pin);
  Button connect=button("Kết nối",(v)->connect(v));add(connect);
  status=text("Ảnh được gửi tới máy tính qua mạng nội bộ, không mã hóa. Chỉ dùng trên mạng tin cậy.",14,muted);add(status);
  root=outer;
 }
 JSONObject post(String mode,byte[] data,String token)throws Exception{
  HttpURLConnection c=(HttpURLConnection)new URL("http://"+host+":8766/"+mode).openConnection(Proxy.NO_PROXY);
  try{
   c.setInstanceFollowRedirects(false);c.setConnectTimeout(4500);c.setReadTimeout(45000);c.setRequestMethod("POST");
   c.setRequestProperty("X-Code",code);c.setRequestProperty("X-Prior",token);
   c.setRequestProperty("Content-Type","image/jpeg");c.setDoOutput(true);c.setFixedLengthStreamingMode(data.length);
   try(OutputStream os=c.getOutputStream()){os.write(data);}
   try(BufferedReader r=new BufferedReader(new InputStreamReader(c.getInputStream(),"UTF-8"))){return new JSONObject(r.readLine());}
  }finally{c.disconnect();}
 }
 void connect(View v){
  host=ip.getText().toString().trim();code=pin.getText().toString().trim();
  if(!android.util.Patterns.IP_ADDRESS.matcher(host).matches()||!host.matches("[0-9.]+")||!code.matches("[0-9]{8}")){status.setText("Kiểm tra IP và mã 8 số.");return;}
  try{if(!InetAddress.getByName(host).isSiteLocalAddress()){status.setText("Nhập IP nội bộ của máy tính.");return;}}catch(Exception e){return;}
  v.setEnabled(false);status.setText("Đang kết nối…");
  worker.execute(()->{
   try{JSONObject o=post("check",new byte[0],"");
    runOnUiThread(()->{v.setEnabled(true);if(!o.optBoolean("ready"))status.setText(o.optString("error"));else dashboard(o);});
   }catch(Exception e){runOnUiThread(()->{v.setEnabled(true);status.setText("Không kết nối được. Kiểm tra IP, Wi-Fi và tường lửa cổng 8766.");});}
  });
 }
 void dashboard(JSONObject o){
  getPreferences(0).edit().putString("ip",host).apply();connected=true;root.removeAllViews();
  headline=text("Chấm phiếu   ·   "+o.optInt("count")+" bài đã lưu",20,pine);headline.setTypeface(Typeface.DEFAULT_BOLD);add(headline);
  controls=new LinearLayout(this);
  scan=button("Quét tự động",v->{if(active)stop();else start();});
  files=button("Chọn nhiều ảnh",v->{stop();Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT);i.addCategory(Intent.CATEGORY_OPENABLE);i.setType("image/*");i.putExtra(Intent.EXTRA_ALLOW_MULTIPLE,true);startActivityForResult(i,7);});
  files.setBackground(round(pine));
  controls.addView(scan,new LinearLayout.LayoutParams(0,-2,1));controls.addView(new View(this),lp(dp(8),1));controls.addView(files,new LinearLayout.LayoutParams(0,-2,1));add(controls);
  status=text("Đã kết nối  •  Đáp án "+o.optString("keys"),15,teal);status.setMaxLines(4);add(status);
  FrameLayout box=new FrameLayout(this);box.setBackground(round(0xff142f30));root.addView(box,new LinearLayout.LayoutParams(-1,0,1));
  view=new SurfaceView(this);view.getHolder().addCallback(this);view.setVisibility(View.GONE);box.addView(view,new FrameLayout.LayoutParams(-1,-1,Gravity.CENTER));
  ScrollView log=new ScrollView(this);log.setBackground(round(Color.WHITE));history=text("KẾT QUẢ\n\nQuét từng phiếu hoặc chọn nhiều ảnh trong thư viện. Bài có cảnh báo sẽ được đánh dấu trong Excel.",15,pine);
  history.setPadding(dp(14),dp(12),dp(14),dp(12));log.addView(history);box.addView(log);history.setTag(log);
  save=button("Xác nhận lưu",v->submit(new byte[0],"save",pending));add(save);save.setVisibility(View.GONE);
  again=button("Quét lại",v->reset());add(again);again.setVisibility(View.GONE);
  TextView footer=text("Kết quả và ảnh đã chấm lưu trên máy tính",13,muted);footer.setGravity(Gravity.CENTER);root.addView(footer);
 }
 void reset(){paused=false;pending=prior="";samples=0;best=0;picked=null;save.setVisibility(View.GONE);again.setVisibility(View.GONE);status.setText("Đặt trọn phiếu vào khung và giữ yên");}
 void start(){
  if(checkSelfPermission("android.permission.CAMERA")!=PackageManager.PERMISSION_GRANTED){requestPermissions(new String[]{"android.permission.CAMERA"},4);return;}
  active=true;epoch++;reset();scan.setText("Dừng quét");((View)history.getTag()).setVisibility(View.GONE);view.setVisibility(View.VISIBLE);
  if(view.getHolder().getSurface().isValid())open();
 }
 public void onRequestPermissionsResult(int n,String[] p,int[] g){super.onRequestPermissionsResult(n,p,g);if(n==4&&g.length>0&&g[0]==0)start();else status.setText("Cần quyền camera để quét. Bạn vẫn có thể chọn ảnh.");}
 void stop(){
  active=false;epoch++;busy=false;release();scan.setText("Quét tự động");view.setVisibility(View.GONE);((View)history.getTag()).setVisibility(View.VISIBLE);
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
  }catch(Exception e){stop();status.setText("Không mở được camera sau. Hãy thử chọn ảnh.");}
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
   samples=0;best=0;picked=null;prior="";status.setText(light<55?"Cần thêm ánh sáng":light>248?"Tránh lóa sáng":"Giữ yên để camera lấy nét");return;
  }
  if(sharp>best){best=sharp;picked=a.clone();}
  if(++samples<4)return;
  byte[] data=picked;picked=null;samples=0;best=0;submit(data,"scan",prior);
 }
 byte[] jpeg(byte[] data,int width,int height)throws Exception{
  ByteArrayOutputStream out=new ByteArrayOutputStream();
  if(!new YuvImage(data,ImageFormat.NV21,width,height,null).compressToJpeg(new Rect(0,0,width,height),93,out))throw new IOException();
  return out.toByteArray();
 }
 void submit(byte[] data,String mode,String token){
  if(busy)return;busy=true;int gen=epoch,width=w,height=h;
  if(token.isEmpty())status.setText("Đang đọc phiếu…");
  worker.execute(()->{
   try{JSONObject o=post(mode,mode.equals("scan")?jpeg(data,width,height):data,token);
    runOnUiThread(()->{if(gen!=epoch)return;busy=false;
     if(o.has("error")){prior="";if(mode.equals("save")){paused=true;again.setVisibility(View.VISIBLE);}status.setText(o.optString("error"));if(o.optBoolean("duplicate")){last=SystemClock.elapsedRealtime()+550;}return;}
     if(o.optBoolean("saved")){record(o);prior="";pending="";paused=false;save.setVisibility(View.GONE);again.setVisibility(View.GONE);
      status.setText("✓ "+o.optString("label")+"\nĐã lưu • Đổi phiếu tiếp theo");
      ((Vibrator)getSystemService(VIBRATOR_SERVICE)).vibrate(VibrationEffect.createOneShot(90,-1));
      last=SystemClock.elapsedRealtime()+1550;
      if(!o.optString("label").matches("SBD [0-9]{6} .*")){paused=true;again.setText("Đã đổi phiếu • Quét tiếp");again.setVisibility(View.VISIBLE);}
      return;}
     prior=o.optString("token");status.setText("Tạm tính  •  "+o.optString("label")+"\nĐang đối chiếu…");
     if(o.optBoolean("review")){
      pending=prior;paused=true;status.setText(o.optString("label")+"\nCần kiểm tra  •  "+o.optJSONArray("flags").optString(0));
      JSONArray warnings=o.optJSONArray("flags");StringBuilder msg=new StringBuilder();
      for(int n=0;n<warnings.length();n++)msg.append("• ").append(warnings.optString(n)).append("\n");
      new AlertDialog.Builder(this).setTitle(o.optString("label")).setMessage(msg.toString()).setNegativeButton("Quét lại",(dialog,id)->reset()).setPositiveButton("Xác nhận lưu",(dialog,id)->{if(active)submit(new byte[0],"save",pending);}).show();
      save.setVisibility(View.VISIBLE);again.setText("Quét lại");again.setVisibility(View.VISIBLE);
     }
    });
   }catch(Exception e){runOnUiThread(()->{if(gen==epoch){busy=false;prior="";status.setText("Mất kết nối. Kiểm tra máy tính.");last=SystemClock.elapsedRealtime()+1400;}});}
  });
 }
 void record(JSONObject o){
  headline.setText("Chấm phiếu   ·   "+o.optInt("count")+" bài đã lưu");
  JSONArray flags=o.optJSONArray("flags");
  prepend(o.optString("label")+(flags!=null&&flags.length()>0?"\n⚠ "+flags.optString(0):"  ✓"));
 }
 void prepend(String s){String old=history.getText().toString();history.setText(s+"\n\n"+old.substring(0,Math.min(12000,old.length())));}
 byte[] read(Uri u)throws Exception{
  BitmapFactory.Options opt=new BitmapFactory.Options();opt.inJustDecodeBounds=true;
  try(InputStream in=getContentResolver().openInputStream(u)){BitmapFactory.decodeStream(in,null,opt);}
  if(opt.outWidth<=0)throw new IOException();
  opt.inSampleSize=1;while(Math.max(opt.outWidth,opt.outHeight)/opt.inSampleSize>3000)opt.inSampleSize*=2;
  opt.inJustDecodeBounds=false;
  try(InputStream in=getContentResolver().openInputStream(u)){
   Bitmap b=BitmapFactory.decodeStream(in,null,opt);if(b==null)throw new IOException();
   ByteArrayOutputStream out=new ByteArrayOutputStream();b.compress(Bitmap.CompressFormat.JPEG,94,out);b.recycle();return out.toByteArray();
  }
 }
 protected void onActivityResult(int n,int result,Intent data){
  super.onActivityResult(n,result,data);if(n!=7||result!=RESULT_OK||data==null)return;
  ArrayList<Uri> list=new ArrayList<>();ClipData clips=data.getClipData();
  if(clips!=null){for(int i=0;i<clips.getItemCount();i++)list.add(clips.getItemAt(i).getUri());}
  else if(data.getData()!=null)list.add(data.getData());
  batching=true;scan.setEnabled(false);files.setEnabled(false);history.setText("");
  worker.execute(()->{
   int ok=0,review=0;
   for(int j=0;j<list.size()&&!isDestroyed();j++){
    int i=j+1;runOnUiThread(()->status.setText("Đang chấm "+i+" / "+list.size()+" • Giữ ứng dụng mở"));
    try{JSONObject o=post("batch",read(list.get(j)),"");
     if(o.optBoolean("saved")){ok++;if(o.optJSONArray("flags").length()>0)review++;runOnUiThread(()->record(o));}
     else runOnUiThread(()->prepend("Ảnh "+i+" • "+o.optString("error")));
    }catch(Exception e){runOnUiThread(()->prepend("Ảnh "+i+" • Lỗi đọc ảnh hoặc kết nối"));}
   }
   String done="Đã lưu "+ok+"/"+list.size()+"  •  "+review+" cần xem lại  •  "+(list.size()-ok)+" bỏ qua";
   runOnUiThread(()->{batching=false;scan.setEnabled(true);files.setEnabled(true);status.setText(done);});
  });
 }
 public void onBackPressed(){if(batching)return;if(active)stop();else if(connected)home();else super.onBackPressed();}
 protected void onPause(){if(active)stop();super.onPause();}
 protected void onDestroy(){worker.shutdownNow();super.onDestroy();}
}
