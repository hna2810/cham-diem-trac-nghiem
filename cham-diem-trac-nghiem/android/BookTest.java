package vn.hna.phieu;
import java.io.*;
import java.util.*;
import javax.imageio.ImageIO;
import java.awt.image.BufferedImage;

class BookTest {
 public static void main(String[] args)throws IOException{
  File dir=new File(args[0]);
  String key=Grade.parse("ABCA","D___","1,5",true);
  String answers=Grade.parse("DB_*","S___","2",false);
  for(int i=1;i<=2;i++){
   ImageIO.write(new BufferedImage(290,88,BufferedImage.TYPE_INT_RGB),"png",new File(dir,"name-"+i+".png"));
   ImageIO.write(new BufferedImage(1080,1590,BufferedImage.TYPE_INT_RGB),"jpg",new File(dir,"marked-"+i+".jpg"));
  }
  try(OutputStream out=new FileOutputStream(new File(dir,"test.xlsx"))){
   Workbook.write(out,key,Arrays.asList("012345002"+answers+"|","000010002"+key+"|"),dir,"Toán & Lý");
  }
 }
}
