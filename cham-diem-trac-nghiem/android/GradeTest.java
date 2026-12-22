package vn.hna.phieu;
class GradeTest {
 public static void main(String[] args){
  String key=Grade.parse("AB","ĐSSĐ ____ DDDD","2 3,5",true);
  if(!Grade.score(key,key).equals("10.00"))throw new AssertionError();
  if(!Grade.score(key,Grade.pad("",96)).equals("0.00"))throw new AssertionError();
  if(!Grade.score(Grade.parse("","DDDD","",true),Grade.parse("","DDSS","",false)).equals("2.50"))throw new AssertionError();
  if(!Grade.score(Grade.parse("","","2",true),Grade.parse("","","_2",false)).equals("10.00"))throw new AssertionError();
  String answers=Grade.parse("DB_*","S___","2",false);
  String testKey=Grade.parse("ABCA","D___","1,5",true);
  String errors=Grade.errorText(testKey,answers);
  for(String text:new String[]{"I.1 · D → A","I.3 · Bỏ trống → C","I.4 · Tô nhiều → A","II.1a · S → Đ","III.1 · 2 → 1,5"})
   if(!errors.contains(text))throw new AssertionError(errors);
  if(!Grade.errors(key,key).isEmpty())throw new AssertionError();
  Grade.requireCode("002","012345002");
  try{Grade.requireCode("002","012345003");throw new AssertionError();}catch(IllegalArgumentException ok){}
  StableScan scan=new StableScan();
  byte[] blur={0},best={1};
  if(scan.add("A",blur,0,10,0)!=null||scan.add("A",blur,0,10,2000)!=null||
     scan.add("B",blur,0,10,3900)!=null||scan.add("B",best,0,30,5000)!=null||
     scan.add("B",blur,0,10,7000)!=null||scan.add("B",blur,0,10,7899)!=null||
     scan.add("B",blur,0,10,7900)!=best)throw new AssertionError("Timed selection");
  if(scan.add("B",blur,0,10,12000)!=null)throw new AssertionError("Stale image");
  System.out.println("OK grades, errors, exam code, 4s focus window, reset");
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
