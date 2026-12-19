package vn.hna.phieu;
class GradeTest {
 public static void main(String[] args){
  String key=Grade.parse("AB","ĐSSĐ ____ DDDD","2 3,5",true);
  if(!Grade.score(key,key).equals("10.00"))throw new AssertionError();
  if(!Grade.score(key,Grade.pad("",96)).equals("0.00"))throw new AssertionError();
  if(!Grade.score(Grade.parse("","DDDD","",true),Grade.parse("","DDSS","",false)).equals("2.50"))throw new AssertionError();
  if(!Grade.score(Grade.parse("","","2",true),Grade.parse("","","_2",false)).equals("10.00"))throw new AssertionError();
  if(args.length>0){
   int n=0,k=0;
   for(String line:args){
    String[] p=line.split(":");
    n++;if(Grade.score(p[0],p[1]).equals(Grade.score(p[0],p[2])))k++;
   }
   System.out.println(k+"/"+n);
  }
 }
}
