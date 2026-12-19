package vn.hna.phieu;
import java.util.*;
import static java.lang.Math.*;

final class Reader {
 static final int NAME_X=462,NAME_Y=302,NAME_W=290,NAME_H=88;
 static final int W=1080,H=1590;
 static final int[][] M=Layout.M;
 int[] paper=new int[W*H];
 byte[] ink=new byte[W*H];
 String flags="";
 int matched;
 String result;
 static final class Dot {
  double x,y,size;
  Dot(double a,double b,double s){x=a;y=b;size=s;}
 }
 ArrayList<Dot> dots=new ArrayList<>();
 void detect(int[] pix,int w,int h){
  int side=max(w,h),k=max(12,side/60);
  byte[] gray=new byte[w*h],mask=new byte[w*h];
  for(int i=0;i<pix.length;i++){
   int p=pix[i];gray[i]=(byte)((77*(p>>16&255)+150*(p>>8&255)+29*(p&255))>>8);
  }
  int[] buf=new int[w*h];
  for(int y=1;y<h-1;y++)for(int x=1;x<w-1;x++){
   int i=y*w+x,g=gray[i]&255;
   if(g>145)continue;
   int bg=max(max(gray[i-min(x,k)]&255,gray[i+min(w-1-x,k)]&255),max(gray[i-w*min(y,k)]&255,gray[i+w*min(h-1-y,k)]&255));
   if(g*100<bg*58)mask[i]=1;
  }
  int[] steps={1,-1,w,-w};
  for(int i=0;i<mask.length;i++)if(mask[i]!=0){
   int l=w,r=0,t=h,b=0,n=1;long sx=0,sy=0;
   buf[0]=i;mask[i]=0;
   for(int j=0;j<n;j++){
    int z=buf[j],x=z%w,y=z/w;
    l=min(x,l);r=max(x,r);t=min(t,y);b=max(y,b);sx+=x;sy+=y;
    for(int d:steps)if(mask[z+d]!=0){mask[z+d]=0;buf[n++]=z+d;}
   }
   int a=r-l+1,c=b-t+1;
   if(min(a,c)<side*.0035||max(a,c)>side*.043||max(a,c)>min(a,c)*2.1||n<.53*a*c)continue;
   dots.add(new Dot((double)sx/n,(double)sy/n,sqrt(n)));
  }
  dots.sort((a,b)->Double.compare(b.size,a.size));
  if(dots.size()>240)dots.subList(240,dots.size()).clear();
 }
 // Fit a projective transform using matched registration marks.
 double[] fit(int[] ids){
  double[][] a=new double[8][9];
  for(int i=0;i<ids.length;i++)if(ids[i]>=0){
   Dot p=dots.get(ids[i]);double x=M[i][0]/1000.,y=M[i][1]/1000.;
   double[][] rows={{x,y,1,0,0,0,-x*p.x,-y*p.x,p.x},{0,0,0,x,y,1,-x*p.y,-y*p.y,p.y}};
   for(double[] v:rows)for(int j=0;j<8;j++)for(int k=0;k<9;k++)a[j][k]+=v[j]*v[k];
  }
  for(int j=0;j<8;j++){
   int b=j;for(int k=j+1;k<8;k++)if(abs(a[k][j])>abs(a[b][j]))b=k;
   double[] v=a[b];a[b]=a[j];a[j]=v;double s=v[j];if(abs(s)<1e-9)return null;
   for(int k=j;k<9;k++)v[k]/=s;
   for(int i=0;i<8;i++)if(i!=j){s=a[i][j];for(int k=j;k<9;k++)a[i][k]-=s*v[k];}
  }
  double[] ret=new double[8];for(int i=0;i<8;i++)ret[i]=a[i][8];return ret;
 }
 int match(double[] h,double tol,int[] ids){
  int count=0;Arrays.fill(ids,-1);
  for(int i=0;i<M.length;i++){
   double x=M[i][0]*.001,y=M[i][1]*.001,z=h[6]*x+h[7]*y+1;
   double u=(h[0]*x+h[1]*y+h[2])/z,v=(h[3]*x+h[4]*y+h[5])/z;
   double best=tol*tol;
   for(int j=0;j<dots.size();j++){
    Dot p=dots.get(j);double dx=p.x-u,dy=p.y-v,d=dx*dx+dy*dy;
    if(d<best){best=d;ids[i]=j;}
   }
   if(ids[i]>=0){for(int k=0;k<i;k++)if(ids[k]==ids[i]){ids[i]=-1;break;}if(ids[i]>=0)count++;}
  }return count;
 }
 double[] register(int side){
  int n=min(22,dots.size());int[] ids=new int[M.length];
  ArrayList<double[]> cand=new ArrayList<>();
  for(int a=0;a<n;a++)for(int b=0;b<n;b++)for(int c=0;c<n;c++){
   Dot o=dots.get(a),p=dots.get(b),q=dots.get(c);
   double ax=p.x-o.x,ay=p.y-o.y,bx=q.x-o.x,by=q.y-o.y;
   double det=ax*by-ay*bx;
   if(det<side*side*.13||abs(ax*bx+ay*by)>det*.42)continue;
   double aspect=(bx*bx+by*by)/(ax*ax+ay*ay);
   if(aspect<1.2||aspect>4)continue;
   for(int sign:new int[]{1,-1}){
    double x=sign>0?.04:1.04,y=sign>0?.04:1.55;
    double[] h={sign*ax,sign*bx/1.51,0,sign*ay,sign*by/1.51,0,0,0,0};
    h[2]=o.x-h[0]*x-h[1]*y;h[5]=o.y-h[3]*x-h[4]*y;
    h[8]=match(h,side*.045,ids);
    if(h[8]>=7)cand.add(h);
   }
  }
  cand.sort((a,b)->Double.compare(b[8],a[8]));
  double[] best=null;double top=0;
  for(int j=0;j<min(cand.size(),100);j++){
   double[] h=cand.get(j);
   for(double k:new double[]{.045,.032,.023,.016,.011,.009}){
    if(match(h,side*k,ids)<6)break;
    double[] next=fit(ids);if(next==null)break;h=next;
    int count=match(h,side*.011,ids);
    double score=count+match(h,side*.005,ids)*.3;
    if(score>top){top=score;best=h;matched=count;}
   }
   if(matched>=30)break;
  }
  if(best==null||matched<15)throw new IllegalArgumentException("Chưa thấy đủ mốc. Giữ thẳng máy và lấy đủ bốn góc.");
  return best;
 }
 void warp(int[] pix,int w,int h,double[] f){
  int[] light=new int[W*H],bg=new int[W*H];
  for(int y=0,i=0;y<H;y++)for(int x=0;x<W;x++,i++){
   double z=f[6]*x+f[7]*y+1000;
   double u=(f[0]*x+f[1]*y+1000*f[2])/z,v=(f[3]*x+f[4]*y+1000*f[5])/z;
   if(u<0||v<0||u>=w-1||v>=h-1)continue;
   int at=(int)v*w+(int)u;
   int a=pix[at],b=pix[at+1],c=pix[at+w],d=pix[at+w+1];
   u-=(int)u;v-=(int)v;
   int p=0xff000000;
   for(int j=0;j<24;j+=8)p|=(int)(((a>>j&255)*(1-u)+(b>>j&255)*u)*(1-v)+((c>>j&255)*(1-u)+(d>>j&255)*u)*v+.5)<<j;
   paper[i]=p;
   light[i]=(77*(p>>16&255)+150*(p>>8&255)+29*(p&255))>>8;
  }
  for(int y=0;y<H;y+=16)for(int x=0;x<W;x+=16){
   int peak=0;
   for(int yy=max(0,y-12);yy<min(H,y+28);yy+=2)for(int xx=max(0,x-12);xx<min(W,x+28);xx+=2)peak=max(peak,light[yy*W+xx]);
   for(int yy=y;yy<min(H,y+16);yy++)Arrays.fill(bg,yy*W+x,yy*W+min(W,x+16),peak);
  }
  int visible=0;
  for(int[] m:M){
   int i=m[1]*W+m[0],s=0;
   for(int y=-3;y<=3;y++)for(int x=-3;x<=3;x++)s+=light[i+y*W+x];
   if(s<bg[i]*49*.62)visible++;
  }
  if(visible<16)throw new IllegalArgumentException("Khung phiếu chưa khớp. Chụp thẳng và rõ hơn.");
  if(visible<26)flags+="Kiểm tra các mốc bị khuất. ";
  int green=0,red=0;
  for(int i=0;i<ink.length;i++){
   int p=paper[i],r=p>>16&255,g=p>>8&255,b=p&255;
   if(i>=580*W&&i<1500*W){
    if(g-r>45&&g-b>25)green++;
    if(r-g>65&&r-b>70)red++;
   }
   int chroma=max(0,max(r,max(g,b))-min(r,min(g,b))-22);
   ink[i]=(byte)min(255,max(chroma,200*max(0,bg[i]-light[i])/max(40,bg[i])));
  }
  if(green>4200&&red>350)throw new IllegalArgumentException("Ảnh có vòng màu chấm điểm. Hãy chọn ảnh gốc.");
 }
 static final class Cell{
  int x,y,group;char value;double score;
  Cell(int[] a){x=a[0];y=a[1];group=a[2];value=(char)a[3];}
 }
 ArrayList<Cell> cells=new ArrayList<>();
 static final int[][] off=new int[5][];
 static{
  for(int k=0;k<5;k++){
   int[] arr=new int[500];int n=0;
   for(int y=-10;y<=10;y++)for(int x=-10;x<=10;x++){
    double r=hypot(x,y);
    if(k==4?r<=6:r>=7.4&&r<=10&&(k==0?y<=-.4*abs(x):k==1?y>=.4*abs(x):k==2?x<=-.4*abs(y):x>=.4*abs(y)))arr[n++]=y*W+x;
   }
   off[k]=Arrays.copyOf(arr,n);
  }
 }
 double avg(int i,int k){
  int sum=0;for(int j:off[k])sum+=ink[i+j]&255;return (double)sum/off[k].length;
 }
 int align(List<Cell> list,int origin,int range,int step){
  double top=-1e9;int best=origin;double[] scores=new double[list.size()];
  for(int y=-range;y<=range;y+=step)for(int x=-range;x<=range;x+=step){
   int shift=origin+y*W+x,j=0;
   for(Cell c:list){
    int i=c.y*W+c.x+shift;
    scores[j++]=min(min(avg(i,0),avg(i,1)),min(avg(i,2),avg(i,3)))-avg(i,4)*.5;
   }
   Arrays.sort(scores);
   double s=scores[(scores.length-1)*3/4]-.015*(x*x+y*y);
   if(s>top){top=s;best=shift;}
  }
  return step==1?best:align(list,best,1,1);
 }
 void move(Cell c,int shift){
  int dy=(int)round((double)shift/W);
  c.x+=shift-W*dy;c.y+=dy;
  if(c.x<10||c.x>=W-10||c.y<10||c.y>=H-10)throw new IllegalArgumentException("Phiếu lệch khung");
  c.score=avg(c.y*W+c.x,4);cells.add(c);
 }
 int[] digitOffsets=new int[10];
 void section(int sec,int start){
  ArrayList<ArrayList<Cell>> blocks=new ArrayList<>();ArrayList<Cell> all=new ArrayList<>();
  for(int[][] block:Layout.G[sec]){
   ArrayList<Cell> l=new ArrayList<>();for(int[] a:block)l.add(new Cell(a));blocks.add(l);all.addAll(l);
  }
  if(sec<2){
   int shift=0;
   for(int y=0;y<10;y++){
    List<Cell> around=new ArrayList<>();
    for(Cell c:all)if(abs(c.value-'0'-y)<=1)around.add(c);
    if(sec==0)digitOffsets[y]=shift=align(around,shift,y==0?12:4,y==0?2:1);
    else shift=align(around,y==0?digitOffsets[y]:shift,y==0?8:3,1);
    for(Cell c:around)if(c.value-'0'==y)move(c,shift);
   }return;
  }
  int mid=blocks.size()/2,base=align(all,start,sec==4?10:16,2),total=0,totalY=0;
  for(int dir:new int[]{-1,1}){
   int shift=base;
   for(int b=dir<0?mid-1:mid;b>=0&&b<blocks.size();b+=dir){
    List<Cell> block=blocks.get(b);shift=align(block,shift,sec==4?6:sec==3?10:8,2);int sy=(int)round((double)shift/W);totalY+=sy;total+=shift-sy*W;
    if(sec==3){for(Cell c:block)move(c,shift);continue;}
    ArrayList<Cell> up=new ArrayList<>(),down=new ArrayList<>();
    for(Cell c:block){if(c.y<(sec==2?715:1340))up.add(c);if(c.y>(sec==2?715:1320))down.add(c);}
    int a=align(up,shift,sec==2?4:6,1),d=align(down,shift,sec==2?4:6,1);
    int ay=(int)round((double)a/W),dy=(int)round((double)d/W);
    for(Cell c:block){
     double t=sec==2?(c.y-654)/122.0:(c.y-1268)/126.0;
     move(c,(int)round((a-ay*W)*(1-t)+(d-dy*W)*t)+W*(int)round(ay*(1-t)+dy*t));
    }
   }
  }
  if(sec==3)section(4,(int)round((double)totalY/blocks.size())*W+6*W+(int)round((double)total/blocks.size()));
 }
 void classify(){
  char[] out=new char[105];Arrays.fill(out,'_');
  int[] limits={0,6,9,49,81,105};
  ArrayList<Double> high=new ArrayList<>();for(Cell c:cells)if(c.score>75)high.add(c.score);
  Collections.sort(high);double level=high.size()<5?0:high.get(high.size()/2);
  for(int s=0;s<5;s++){
   List<Double> vals=new ArrayList<>();for(Cell c:cells)if(c.group>=limits[s]&&c.group<limits[s+1])vals.add(c.score);
   Collections.sort(vals);double base=vals.get(vals.size()*4/10),low=max(max(26,base+18),level*.45),sure=max(base+32,level*.62);
   for(int g=limits[s];g<limits[s+1];g++){
    double best=0,next=0;char ch='_';
    for(Cell c:cells)if(c.group==g){
     if(c.score>best){next=best;best=c.score;ch=c.value;}else next=max(next,c.score);
    }
    if(best>=low)out[g]=next>=low&&!(best>=sure&&next<best*.55)?'*':ch;
    if(best>=low-3&&(best<sure||next>=max(low-3,.35*best))){
     flags+=(g<6?"SBD":g<9?"Mã đề":g<49?"I."+(g-8):g<81?"II."+(1+(g-49)/4):"III."+(1+(g-81)/4))+" ";
    }
   }
  }
  result=new String(out);
 }
 Reader(int[] pixels,int w,int h){
  if(min(w,h)<500)throw new IllegalArgumentException("Ảnh quá nhỏ");
  detect(pixels,w,h);warp(pixels,w,h,register(max(w,h)));
  for(int i=0;i<4;i++)section(i,0);
  classify();
 }
}
