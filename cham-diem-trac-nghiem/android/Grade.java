package vn.hna.phieu;
import java.util.*;
final class Grade {
 static String pad(String s,int n){
  if(s.length()>n)throw new IllegalArgumentException("Quá "+n+" ký tự");
  StringBuilder b=new StringBuilder(s);
  while(b.length()<n)b.append('_');
  return b.toString();
 }
 static String parse(String one,String two,String three,boolean key){
  String a=one.toUpperCase(Locale.ROOT).replaceAll("\\s+","");
  String b=two.toUpperCase(Locale.ROOT).replace('Đ','D').replaceAll("\\s+","");
  if(!a.matches("[ABCD_*]{0,40}"))throw new IllegalArgumentException("Kiểm tra phần I");
  if(!b.matches("[DS_*]{0,32}")||b.length()%4!=0)throw new IllegalArgumentException("Phần II cần 4 ý mỗi câu");
  String s=pad(a,40)+pad(b,32);
  for(String v:three.trim().replace('.',',').split("\\s+")){
   if(!v.matches("[0-9,_*\\-]{0,4}")||(key&&!v.matches("_*|-?[0-9]+(,[0-9]+)?")))throw new IllegalArgumentException("Kiểm tra phần III");
   s+=pad(v,4);
  }
  if(key&&(s.contains("*")||s.matches("_*")))throw new IllegalArgumentException("Cần điền đáp án hợp lệ");
  return pad(s,96);
 }
 static String part(String s,int start,int end){
  StringBuilder b=new StringBuilder();
  for(int i=start;i<end;i+=4){
   String v=s.substring(i,i+4);
   if(start==72)v=v.replaceAll("^_+|_+$","");
   b.append(v.isEmpty()?"_":v).append(' ');
  }
  return b.toString().trim();
 }
 static String numeric(String s,int i){return s.substring(i,i+4).replaceAll("^_+|_+$","");}
 static String show(String v,int i){return i>=40&&i<72&&v.equals("D")?"Đ":v;}
 static ArrayList<String> errors(String k,String s){
  ArrayList<String> out=new ArrayList<>();
  for(int i=0;i<96;i+=i<72?1:4){
   String want=i<72?k.substring(i,i+1).replace("_",""):numeric(k,i);
   String got=i<72?s.substring(i,i+1).replace("_",""):numeric(s,i);
   if(want.isEmpty()||want.equals(got))continue;
   String name=i<40?"I."+(i+1):i<72?"II."+(1+(i-40)/4)+(char)('a'+(i-40)%4):"III."+(1+(i-72)/4);
   String reason=got.isEmpty()?"Bỏ trống":got.contains("*")?"Tô nhiều":show(got,i);
   out.add(name+" · "+reason+" → "+show(want,i));
  }
  return out;
 }
 static String errorText(String k,String s){
  List<String> list=errors(k,s);
  return list.isEmpty()?"Không có lỗi":String.join("   •   ",list);
 }
 static void requireCode(String code,String raw){
  if(!code.isEmpty()&&!code.equals(raw.substring(6,9)))
   throw new IllegalArgumentException("Mã trên phiếu "+raw.substring(6,9)+" khác mã đã chọn "+code+". Kiểm tra hoặc đổi đề.");
 }
 static int[] ladder={0,10,25,50,100};
 static String score(String k,String s){
  int total=0,max=0;
  for(int i=0;i<40;i++)if(k.charAt(i)!='_'){
   max+=25;if(k.charAt(i)==s.charAt(i))total+=25;
  }
  for(int i=40;i<72;i+=4){
   int n=0,ok=0;
   for(int j=i;j<i+4;j++)if(k.charAt(j)!='_'){
    n++;if(k.charAt(j)==s.charAt(j))ok++;
   }
   if(n>0){max+=100;total+=ok==n?100:ladder[ok];}
  }
  for(int i=72;i<96;i+=4){
   String v=k.substring(i,i+4).replace("_","");
   if(!v.isEmpty()){
    max+=50;if(v.equals(numeric(s,i)))total+=50;
   }
  }
  if(max==0)throw new IllegalArgumentException("Chưa có đáp án");
  return String.format(Locale.US,"%.2f",10.0*total/max);
 }
}
