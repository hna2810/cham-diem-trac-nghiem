package vn.hna.phieu;
import android.app.Dialog;
import android.graphics.*;
import android.view.*;
import android.widget.*;

final class Album {
 static void show(Main m,int index){
  if(m.locked())return;
  Dialog dialog=new Dialog(m,android.R.style.Theme_Material_Light_NoActionBar);
  LinearLayout body=new LinearLayout(m);body.setOrientation(LinearLayout.VERTICAL);
  body.setBackgroundColor(m.paper);body.setPadding(m.dp(14),m.dp(28),m.dp(14),m.dp(24));body.setFitsSystemWindows(true);
  String raw=m.row(index),answers=raw.substring(9,105);
  body.addView(m.text("Ảnh đã chấm   ·   "+index+" / "+m.count(),20,m.pine));
  body.addView(m.text(m.label(raw),15,m.teal));
  ScrollView scroll=new ScrollView(m);body.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
  LinearLayout content=new LinearLayout(m);content.setOrientation(LinearLayout.VERTICAL);scroll.addView(content);
  TextView hint=m.text("Đang mở ảnh…",14,m.muted);content.addView(hint);
  HorizontalScrollView pan=new HorizontalScrollView(m);pan.setFillViewport(true);content.addView(pan,m.lp(-1,-2));
  ImageView image=new ImageView(m);image.setAdjustViewBounds(true);image.setScaleType(ImageView.ScaleType.FIT_CENTER);pan.addView(image);
  image.setOnClickListener(v->{
   boolean zoom=!image.isSelected();image.setSelected(zoom);
   int width=pan.getWidth()*(zoom?3:1);
   image.setLayoutParams(new FrameLayout.LayoutParams(width,width*Reader.H/Reader.W));
  });
  content.addView(m.text("Bài làm → Đáp án",16,m.pine));
  content.addView(m.text(Grade.errorText(m.key,answers),16,0xffa33220));
  LinearLayout nav=new LinearLayout(m);body.addView(nav);
  Button prev=m.button("‹ Trước",v->{dialog.dismiss();show(m,index-1);});
  Button next=m.button("Sau ›",v->{dialog.dismiss();show(m,index+1);});
  for(Button b:new Button[]{prev,m.button("Đóng",v->dialog.dismiss()),next}){
   LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(0,-2,1);p.setMargins(m.dp(2),0,m.dp(2),0);nav.addView(b,p);b.setEnabled(false);
  }
  dialog.setContentView(body);dialog.setCancelable(false);dialog.show();
  m.busy=true;
  m.worker.execute(()->{
   Bitmap bitmap=null;
   try{m.ensureMarked(index);bitmap=BitmapFactory.decodeFile(m.marked(index).getPath());}catch(Exception ignored){}
   Bitmap loaded=bitmap;
   m.runOnUiThread(()->{
    m.busy=false;if(m.isDestroyed())return;
    dialog.setCancelable(true);nav.getChildAt(1).setEnabled(true);
    prev.setEnabled(index>1);next.setEnabled(index<m.count());
    prev.setAlpha(index>1?1f:.35f);next.setAlpha(index<m.count()?1f:.35f);
    if(loaded==null){hint.setText("Không mở được ảnh đã chấm. Kiểm tra ảnh gốc.");return;}
    hint.setText("Chạm để phóng to • Xanh là đáp án đúng, đỏ là sai hoặc thiếu.");
    int width=pan.getWidth()>0?pan.getWidth():m.getResources().getDisplayMetrics().widthPixels-m.dp(28);
    image.setLayoutParams(new FrameLayout.LayoutParams(width,width*Reader.H/Reader.W));image.setImageBitmap(loaded);
   });
  });
 }
}
