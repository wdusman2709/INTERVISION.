from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.units import mm
from xml.sax.saxutils import escape

def evaluation_pdf(row):
    result=row.get('result') or {}
    buf=BytesIO(); doc=SimpleDocTemplate(buf,pagesize=A4,rightMargin=18*mm,leftMargin=18*mm,topMargin=16*mm,bottomMargin=16*mm)
    styles=getSampleStyleSheet(); story=[Paragraph('INTERVISION — Evaluation Report',styles['Title']),Spacer(1,8)]
    story += [Paragraph(f"<b>Evaluation:</b> #{row.get('id','—')} &nbsp; <b>Type:</b> {escape(str(row.get('evaluation_type','')))}",styles['BodyText']),
      Paragraph(f"<b>Overall score:</b> {result.get('overall_score',row.get('overall_score','—'))}/100",styles['Heading2']),
      Paragraph('<b>Task</b><br/>'+escape(str(row.get('prompt','')))[:5000],styles['BodyText']),
      Paragraph('<b>Submission</b><br/>'+escape(str(row.get('response_text','')))[:7000].replace('\n','<br/>'),styles['BodyText']),Spacer(1,8)]
    data=[['Dimension','Weight','Score','Reason']]
    dims=result.get('dimensions',{}); weights=result.get('dimension_weights',{}); reasons=result.get('dimension_feedback',{})
    for k,v in dims.items(): data.append([k.replace('_',' ').title(),f"{weights.get(k,0)}%",'N/A' if v is None else f'{v}/100',str(reasons.get(k,''))[:180]])
    t=Table(data,colWidths=[35*mm,18*mm,20*mm,110*mm],repeatRows=1)
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#172554')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),.3,colors.grey),('VALIGN',(0,0),(-1,-1),'TOP'),('FONTSIZE',(0,0),(-1,-1),8),('LEFTPADDING',(0,0),(-1,-1),5),('RIGHTPADDING',(0,0),(-1,-1),5)]))
    story += [t,Spacer(1,10)]
    for title,key in [('Strengths','strengths'),('Improvements','improvements'),('Missing concepts','missing_concepts'),('Recommended next steps','suggested_next_steps'),('Feedback','feedback')]:
        story.append(Paragraph(title,styles['Heading3']))
        val=result.get(key,[])
        if isinstance(val,list):
            story.extend(Paragraph('• '+escape(str(x)),styles['BodyText']) for x in val[:15])
        else: story.append(Paragraph(escape(str(val)),styles['BodyText']))
        story.append(Spacer(1,5))
    doc.build(story); return buf.getvalue()
