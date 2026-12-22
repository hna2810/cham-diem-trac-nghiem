package vn.hna.phieu;

// The timer belongs to one continuous series of successful, identical OMR reads.
final class StableScan {
 private String raw;
 private long first,last;
 private int count,flags;
 private double focus;
 private byte[] best;
 void reset(){raw=null;best=null;count=0;}
 int remaining(long now){return (int)Math.max(0,(first+4000-now+999)/1000);}
 byte[] add(String value,byte[] image,int doubts,double sharp,long now){
  if(!value.equals(raw)||now-last>2300){
   reset();raw=value;first=now;
  }
  count++;last=now;
  if(best==null||doubts<flags||(doubts==flags&&sharp>focus)){
   best=image;flags=doubts;focus=sharp;
  }
  return count>=3&&remaining(now)==0?best:null;
 }
}
