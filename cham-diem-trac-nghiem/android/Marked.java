package vn.hna.phieu;
import android.graphics.*;
import android.util.AtomicFile;
import java.io.*;

// Draw on the registered sheet using the positions corrected by Reader.
final class Marked {
 static final int GREEN=0xff00834e,RED=0xffdb1839;
 static void write(File file,Reader reader,String k,String s)throws IOException{
  Bitmap b=Bitmap.createBitmap(Reader.W,Reader.H,Bitmap.Config.ARGB_8888);
  try{
   b.setPixels(reader.paper,0,Reader.W,0,0,Reader.W,Reader.H);
   Canvas canvas=new Canvas(b);
   Paint paint=new Paint(Paint.ANTI_ALIAS_FLAG);
   paint.setStrokeWidth(3);paint.setTypeface(Typeface.DEFAULT_BOLD);paint.setTextSize(21);
   Rect[] bounds=new Rect[6];
   for(Reader.Cell c:reader.cells){
    int i=c.group-9;
    if(i<0)continue;
    int x=c.x,y=c.y;
    if(i>=72){
     int j=(i-72)/4;
     if(bounds[j]==null)bounds[j]=new Rect(x-14,y-14,x+14,y+14);
     else bounds[j].union(x-14,y-14,x+14,y+14);
     continue;
    }
    char want=k.charAt(i),got=s.charAt(i);
    if(want=='_')continue;
    if(c.value==want||c.value==got){
     paint.setStyle(Paint.Style.STROKE);paint.setColor(c.value==want?GREEN:RED);
     canvas.drawCircle(x,y,10.5f,paint);
     if(c.value!=want){
      canvas.drawLine(x-7,y-7,x+7,y+7,paint);canvas.drawLine(x-7,y+7,x+7,y-7,paint);
     }
    }
    if((got=='_'||got=='*')&&c.value==(i<40?'A':'D')){
     paint.setStyle(Paint.Style.FILL);paint.setColor(RED);canvas.drawText(got=='_'?"–":"!",x-24,y+7,paint);
    }
   }
   for(int i=72;i<96;i+=4){
    String want=Grade.numeric(k,i);if(want.isEmpty())continue;
    boolean ok=want.equals(Grade.numeric(s,i));
    Rect r=bounds[(i-72)/4];
    paint.setColor(ok?GREEN:RED);paint.setStyle(Paint.Style.STROKE);canvas.drawRect(r,paint);
    paint.setStyle(Paint.Style.FILL);canvas.drawRect(r.left,r.bottom,r.right,r.bottom+28,paint);
    paint.setColor(Color.WHITE);canvas.drawText((ok?"✓ ":"→ ")+want,r.left+6,r.bottom+21,paint);
   }
   paint.setColor(0xff073f40);paint.setStyle(Paint.Style.FILL);canvas.drawRect(70,1505,1010,1561,paint);
   paint.setColor(Color.WHITE);paint.setTextSize(23);
   canvas.drawText(Grade.score(k,s)+" / 10     •     "+Grade.errors(k,s).size()+" lỗi     •     Xanh  Đáp án đúng      Đỏ  Sai / thiếu",95,1542,paint);
   AtomicFile target=new AtomicFile(file);
   FileOutputStream stream=target.startWrite();
   try{
    if(!b.compress(Bitmap.CompressFormat.JPEG,89,stream))throw new IOException();
    target.finishWrite(stream);
   }catch(IOException e){target.failWrite(stream);throw e;}
  }finally{b.recycle();}
 }
}
