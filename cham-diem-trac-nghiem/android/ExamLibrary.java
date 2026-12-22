package vn.hna.phieu;
import android.content.Context;
import android.content.SharedPreferences;
import java.io.File;
import java.util.*;

final class ExamLibrary {
 private final Context context;
 private final SharedPreferences index;
 private static final String LEGACY="offline";
 String id;
 ExamLibrary(Context c){
  context=c;index=c.getSharedPreferences("exams",0);
  select(index.getString("selected",""));
 }
 SharedPreferences data(String item){return context.getSharedPreferences(item,0);}
 List<String> ids(){
  List<String> items=new ArrayList<>();
  if(!data(LEGACY).getString("key","").isEmpty())items.add(LEGACY);
  for(String item:index.getStringSet("items",Collections.emptySet()))
   if(!data(item).getString("key","").isEmpty())items.add(item);
  Collections.sort(items,(a,b)->title(a).compareToIgnoreCase(title(b)));
  return items;
 }
 String title(String item){
  String saved=data(item).getString("title",null);
  if(saved!=null)return saved;
  if(item.equals(LEGACY))return "Đợt chấm cũ";
  Set<String> used=new HashSet<>();
  for(String other:index.getStringSet("items",Collections.emptySet()))used.add(data(other).getString("title",""));
  int n=1;while(used.contains("Đề "+n))n++;
  return "Đề "+n;
 }
 String code(){return data(id).getString("code","");}
 String label(String item){
  String code=data(item).getString("code","");
  return title(item)+(code.isEmpty()?"":" · "+code)+"  ("+data(item).getInt("n",0)+" bài)";
 }
 void select(String item){
  List<String> all=ids();
  if(!all.contains(item))item=all.isEmpty()?"":all.get(0);
  if(item.isEmpty())create();
  else{id=item;index.edit().putString("selected",item).apply();}
 }
 void create(){id="exam-"+UUID.randomUUID();}
 void cancel(){select(index.getString("selected",""));}
 boolean editingNew(){return !data(id).contains("key");}
 File dir(){return id.equals(LEGACY)?context.getFilesDir():new File(context.getFilesDir(),id);}
 void validate(String title,String code){
  if(title.isEmpty()||title.length()>60)throw new IllegalArgumentException("Tên đề cần từ 1 đến 60 ký tự");
  if(!code.matches("([0-9]{3})?"))throw new IllegalArgumentException("Mã đề gồm 3 chữ số hoặc để trống");
  for(String item:ids())if(!item.equals(id)&&title(item).equalsIgnoreCase(title)&&data(item).getString("code","").equals(code))
   throw new IllegalArgumentException("Trùng đề đã lưu. Hãy đổi tên hoặc mã.");
  SharedPreferences d=data(id);
  for(int i=1;i<=d.getInt("n",0);i++)Grade.requireCode(code,d.getString("r"+i,""));
 }
 boolean save(String title,String code,String key){
  if(!data(id).edit().putString("title",title).putString("code",code).putString("key",key).commit())return false;
  Set<String> items=new HashSet<>(index.getStringSet("items",Collections.emptySet()));
  if(!id.equals(LEGACY))items.add(id);
  return index.edit().putStringSet("items",items).putString("selected",id).commit();
 }
 boolean forget(){
  if(!data(id).edit().clear().commit())return false;
  Set<String> items=new HashSet<>(index.getStringSet("items",Collections.emptySet()));
  items.remove(id);
  index.edit().putStringSet("items",items).remove("selected").apply();
  if(!id.equals(LEGACY))dir().delete();
  select("");return true;
 }
}
