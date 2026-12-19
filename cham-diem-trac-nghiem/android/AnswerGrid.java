package vn.hna.phieu;
import android.graphics.*;
import android.view.*;
import android.widget.*;
import android.text.InputFilter;
final class AnswerGrid extends LinearLayout {
 final Main m;
 final char[] cells;
 final EditText[] numbers=new EditText[6];
 final LinearLayout[] pages=new LinearLayout[3];
 final TextView[] tabs=new TextView[3];
 final TextView hint;
 final String[] help={"Chọn A–D. Chạm lại để bỏ chọn.","Chạm từng ý để đổi giữa Đúng, Sai và bỏ trống.","Mỗi câu tối đa 4 ký tự, gồm cả dấu âm và dấu phẩy."};
 LinearLayout line(LinearLayout parent){
  LinearLayout l=new LinearLayout(m);l.setGravity(Gravity.CENTER_VERTICAL);
  parent.addView(l,m.lp(-1,-2));return l;
 }
 TextView cell(LinearLayout l,String label,int height){
  TextView t=m.text(label,15,m.pine);t.setGravity(Gravity.CENTER);
  LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(0,m.dp(height),1);
  p.setMargins(m.dp(2),m.dp(2),m.dp(2),m.dp(2));l.addView(t,p);return t;
 }
 void paint(TextView t,boolean selected){
  t.setBackground(m.round(selected?m.teal:Color.WHITE));t.setTextColor(selected?Color.WHITE:m.pine);
  t.setTypeface(Typeface.DEFAULT_BOLD);
 }
 void select(int k){
  for(int j=0;j<3;j++){paint(tabs[j],j==k);pages[j].setVisibility(j==k?VISIBLE:GONE);}
  hint.setText(help[k]);
 }
 void mark(TextView t,char c){
  t.setText(c=='D'?"Đ":c=='S'?"S":c=='*'?"?":"—");
  paint(t,c!='_');if(c=='S'||c=='*')t.setBackground(m.round(0xffad4929));
 }
 AnswerGrid(Main a,String s){
  super(a);m=a;cells=s.toCharArray();setOrientation(VERTICAL);
  LinearLayout nav=line(this);
  String[] labels={"I · A–D","II · Đ/S","III · Số"};
  hint=m.text("",14,m.muted);addView(hint);
  for(int i=0;i<3;i++){
   final int k=i;tabs[i]=cell(nav,labels[i],46);tabs[i].setOnClickListener(v->{select(k);post(()->{if(getParent() instanceof LinearLayout&&getParent().getParent() instanceof ScrollView)((ScrollView)getParent().getParent()).scrollTo(0,0);});});
   LinearLayout page=pages[i]=new LinearLayout(m);page.setOrientation(VERTICAL);addView(page);
   LinearLayout header=line(page);
   if(i<2)for(String h:(i==0?"Câu A B C D":"Câu a b c d").split(" "))cell(header,h,34).setTextColor(m.muted);
   for(int j=0;j<(i==0?40:i==1?8:6);j++){
    final int n=j;LinearLayout row=line(page);
    TextView num=cell(row,""+(j+1),44);num.setTypeface(Typeface.DEFAULT_BOLD);
    if(i==0){
     TextView[] options=new TextView[4];
     if(cells[n]=='*')num.setText((n+1)+" !");
     for(int z=0;z<4;z++){
      char c=(char)('A'+z);TextView t=options[z]=cell(row,""+c,44);
      paint(t,cells[n]==c);t.setContentDescription("Câu "+(n+1)+" "+c);
      t.setOnClickListener(v->{cells[n]=cells[n]==c?'_':c;num.setText(""+(n+1));
       for(int b=0;b<4;b++)paint(options[b],cells[n]=='A'+b);});
     }
    }else if(i==1){
     for(int z=0;z<4;z++){
      int pos=40+j*4+z;TextView t=cell(row,"",44);mark(t,cells[pos]);
      t.setOnClickListener(v->{char c=cells[pos];cells[pos]=c=='D'?'S':c=='S'?'_':'D';mark(t,cells[pos]);});
     }
    }else{
     EditText e=numbers[j]=m.input("Bỏ trống");
     e.setInputType(android.text.InputType.TYPE_CLASS_TEXT|android.text.InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
     e.setFilters(new InputFilter[]{new InputFilter.LengthFilter(4)});
     e.setText(s.substring(72+4*j,76+4*j).replaceAll("^_+|_+$",""));
     LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(0,m.dp(52),4);p.setMargins(0,m.dp(4),0,m.dp(4));row.addView(e,p);
    }
   }
  }
  select(0);
 }
 String value(boolean key){
  StringBuilder b=new StringBuilder();
  for(EditText e:numbers){
   String v=e.getText().toString().trim();
   if(v.matches(".*\\s+.*"))throw new IllegalArgumentException("Mỗi câu chỉ nhập một số");
   b.append(v.isEmpty()?"_":v).append(' ');
  }
  return Grade.parse(new String(cells,0,40),new String(cells,40,32),b.toString(),key);
 }
}