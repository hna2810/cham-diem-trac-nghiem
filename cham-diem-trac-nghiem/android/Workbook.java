package vn.hna.phieu;
import java.io.*;
import java.util.zip.*;
import java.util.*;
final class Workbook {
 static final String S="http://schemas.openxmlformats.org/spreadsheetml/2006/main",
 R="http://schemas.openxmlformats.org/officeDocument/2006/relationships",
 D="http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing",
 A="http://schemas.openxmlformats.org/drawingml/2006/main";
 static String esc(String v){return v.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;");}
 static void add(ZipOutputStream z,String name,String xml)throws IOException{
  z.putNextEntry(new ZipEntry(name));z.write(xml.getBytes("UTF-8"));z.closeEntry();
 }
 static String rel(int id,String kind,String path){
  return "<Relationship Id='rId"+id+"' Type='"+R+"/"+kind+"' Target='"+path+"'/>";
 }
 static String rels(String entries){
  return "<Relationships xmlns='http://schemas.openxmlformats.org/package/2006/relationships'>"+entries+"</Relationships>";
 }
 static String pic(int row,int n,boolean marked){
  String size=marked?"cx='1714500' cy='2524125'":"cx='1885950' cy='571500'";
  return "<xdr:oneCellAnchor><xdr:from><xdr:col>"+(marked?9:2)+"</xdr:col><xdr:colOff>47625</xdr:colOff><xdr:row>"+row+"</xdr:row><xdr:rowOff>38100</xdr:rowOff></xdr:from>"+
   "<xdr:ext "+size+"/><xdr:pic><xdr:nvPicPr><xdr:cNvPr id='"+n+"' name='"+(marked?"Phiếu ":"Tên ")+n+"'/><xdr:cNvPicPr/></xdr:nvPicPr>"+
   "<xdr:blipFill><a:blip r:embed='rId"+n+"'/><a:stretch><a:fillRect/></a:stretch></xdr:blipFill>"+
   "<xdr:spPr><a:prstGeom prst='rect'><a:avLst/></a:prstGeom></xdr:spPr></xdr:pic><xdr:clientData/></xdr:oneCellAnchor>";
 }
 static String row(int i,String... values){
  StringBuilder s=new StringBuilder("<row r='"+(i+1)+"' ht='"+(i==0?28:210)+"' customHeight='1'>");
  for(int j=0;j<values.length;j++){
   boolean number=i>0&&(j==0||j==4);
   s.append("<c r='"+(char)('A'+j)+(i+1)+"' s='"+(i==0?1:0)+"' ");
   s.append(number?"><v>"+values[j]+"</v>":"t='inlineStr'><is><t>"+esc(values[j])+"</t></is>");
   s.append("</c>");
  }
  return s.append("</row>").toString();
 }
 static void write(OutputStream out,String key,List<String> rows,File dir,String title)throws IOException{
  try(ZipOutputStream z=new ZipOutputStream(out)){
   String type="application/vnd.openxmlformats-officedocument.";
   add(z,"[Content_Types].xml","<Types xmlns='http://schemas.openxmlformats.org/package/2006/content-types'>"+
    "<Default Extension='rels' ContentType='application/vnd.openxmlformats-package.relationships+xml'/><Default Extension='xml' ContentType='application/xml'/><Default Extension='png' ContentType='image/png'/><Default Extension='jpg' ContentType='image/jpeg'/>"+
    "<Override PartName='/xl/workbook.xml' ContentType='"+type+"spreadsheetml.sheet.main+xml'/><Override PartName='/xl/worksheets/sheet1.xml' ContentType='"+type+"spreadsheetml.worksheet+xml'/>"+
    "<Override PartName='/xl/styles.xml' ContentType='"+type+"spreadsheetml.styles+xml'/><Override PartName='/xl/drawings/drawing1.xml' ContentType='"+type+"drawing+xml'/></Types>");
   add(z,"_rels/.rels",rels(rel(1,"officeDocument","xl/workbook.xml")));
   add(z,"xl/workbook.xml","<workbook xmlns='"+S+"' xmlns:r='"+R+"'><sheets><sheet name='Bảng điểm' sheetId='1' r:id='rId1'/></sheets></workbook>");
   add(z,"xl/_rels/workbook.xml.rels",rels(rel(1,"worksheet","worksheets/sheet1.xml")+rel(2,"styles","styles.xml")));
   add(z,"xl/styles.xml","<styleSheet xmlns='"+S+"'><fonts count='2'><font><sz val='11'/><name val='Calibri'/></font><font><b/><color rgb='FFFFFFFF'/><sz val='11'/><name val='Calibri'/></font></fonts>"+
    "<fills count='3'><fill><patternFill patternType='none'/></fill><fill><patternFill patternType='gray125'/></fill><fill><patternFill patternType='solid'><fgColor rgb='FF09675F'/><bgColor indexed='64'/></patternFill></fill></fills>"+
    "<borders count='1'><border/></borders><cellStyleXfs count='1'><xf numFmtId='0' fontId='0' fillId='0' borderId='0'/></cellStyleXfs><cellXfs count='2'>"+
    "<xf numFmtId='0' fontId='0' fillId='0' borderId='0' xfId='0' applyAlignment='1'><alignment vertical='center' horizontal='center' wrapText='1'/></xf>"+
    "<xf numFmtId='0' fontId='1' fillId='2' borderId='0' xfId='0' applyFont='1' applyFill='1' applyAlignment='1'><alignment horizontal='center' vertical='center'/></xf></cellXfs><cellStyles count='1'><cellStyle name='Normal' xfId='0' builtinId='0'/></cellStyles></styleSheet>");
   StringBuilder sheet=new StringBuilder("<worksheet xmlns='"+S+"' xmlns:r='"+R+"'><sheetViews><sheetView workbookViewId='0'><pane ySplit='1' topLeftCell='A2' state='frozen'/></sheetView></sheetViews><cols>");
   int[] widths={8,14,38,12,12,36,46,44,34,30,65,42};
   for(int j=1;j<=widths.length;j++)sheet.append("<col min='"+j+"' max='"+j+"' width='"+widths[j-1]+"' customWidth='1'/>");
   sheet.append("</cols><sheetData>").append(row(0,"STT","SBD","Họ và tên trên phiếu","Mã đề","Điểm","Cần kiểm tra","Phần I","Phần II","Phần III","Ảnh đã chấm","Lỗi sai · Bài làm → Đáp án","Tên đề"));
   StringBuilder drawing=new StringBuilder("<xdr:wsDr xmlns:xdr='"+D+"' xmlns:a='"+A+"' xmlns:r='"+R+"'>"),links=new StringBuilder();
   for(int i=1;i<=rows.size();i++){
    String r=rows.get(i-1),s=r.substring(9,105);
    File name=new File(dir,"name-"+i+".png"),marked=new File(dir,"marked-"+i+".jpg");
    sheet.append(row(i,""+i,r.substring(0,6),name.length()>0?"":"Thiếu ảnh",r.substring(6,9),Grade.score(key,s),r.substring(106),s.substring(0,40),Grade.part(s,40,72),Grade.part(s,72,96),marked.length()>0?"":"Thiếu ảnh",Grade.errorText(key,s),title));
    for(File f:new File[]{name,marked})if(f.length()>0){
     int id=f==name?i:i+rows.size();
     String file=f.getName();drawing.append(pic(i,id,f==marked));links.append(rel(id,"image","../media/"+file));
     z.putNextEntry(new ZipEntry("xl/media/"+file));
     try(InputStream in=new FileInputStream(f)){byte[] buf=new byte[8192];int n;while((n=in.read(buf))!=-1)z.write(buf,0,n);}
     z.closeEntry();
    }
   }
   add(z,"xl/worksheets/sheet1.xml",sheet.append("</sheetData><drawing r:id='rId1'/></worksheet>").toString());
   add(z,"xl/worksheets/_rels/sheet1.xml.rels",rels(rel(1,"drawing","../drawings/drawing1.xml")));
   add(z,"xl/drawings/drawing1.xml",drawing.append("</xdr:wsDr>").toString());
   add(z,"xl/drawings/_rels/drawing1.xml.rels",rels(links.toString()));
  }
 }
}
