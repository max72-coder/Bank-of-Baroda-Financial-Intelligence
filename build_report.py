"""Build the executive PDF report from generated output tables."""
from pathlib import Path
import pandas as pd
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak, KeepTogether
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from xml.sax.saxutils import escape

ROOT=Path(__file__).resolve().parent; O=ROOT/'outputs'
a=pd.read_csv(O/'annual_metrics.csv'); p=pd.read_csv(O/'peer_metrics.csv'); s=pd.read_csv(O/'stress_scenarios.csv'); h=pd.read_csv(ROOT/'data/bob_half_year.csv'); sources=pd.read_csv(ROOT/'data/sources.csv')
navy=colors.HexColor('#172F44'); teal=colors.HexColor('#13857D'); orange=colors.HexColor('#DB681E'); gray=colors.HexColor('#526779'); pale=colors.HexColor('#F2F6F8'); line=colors.HexColor('#DCE4E9')
styles=getSampleStyleSheet(); styles.add(ParagraphStyle(name='Hero',fontName='Helvetica-Bold',fontSize=25,leading=30,textColor=navy,spaceAfter=9)); styles.add(ParagraphStyle(name='Deck',fontName='Helvetica',fontSize=11,leading=16,textColor=gray,spaceAfter=14)); styles.add(ParagraphStyle(name='Head',fontName='Helvetica-Bold',fontSize=14,leading=18,textColor=navy,spaceBefore=12,spaceAfter=7)); styles.add(ParagraphStyle(name='BodyX',fontName='Helvetica',fontSize=10.1,leading=14.8,textColor=navy,spaceAfter=8)); styles.add(ParagraphStyle(name='SmallX',fontName='Helvetica',fontSize=8.7,leading=12.5,textColor=gray,spaceAfter=5)); styles.add(ParagraphStyle(name='CellX',fontName='Helvetica',fontSize=9,leading=12,textColor=navy)); styles.add(ParagraphStyle(name='WhiteX',fontName='Helvetica-Bold',fontSize=9,leading=12,textColor=colors.white)); styles.add(ParagraphStyle(name='Kpi',fontName='Helvetica-Bold',fontSize=17,leading=21,textColor=teal)); styles.add(ParagraphStyle(name='KpiLabel',fontName='Helvetica',fontSize=8.5,leading=12,textColor=gray));
P=lambda t,st='BodyX':Paragraph(t,styles[st]); story=[]
def table(headers,rows,widths):
    values=[[P(str(x),'WhiteX') for x in headers]]+[[P(str(x),'CellX') for x in row] for row in rows]
    t=Table(values,colWidths=widths,repeatRows=1,hAlign='LEFT'); t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),navy),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,pale]),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('LEFTPADDING',(0,0),(-1,-1),9),('RIGHTPADDING',(0,0),(-1,-1),9),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7),('LINEBELOW',(0,0),(-1,0),1,navy),('LINEBELOW',(0,-1),(-1,-1),.5,line)])); return t

def head(section,title,deck):
    story.extend([P(section.upper(),'SmallX'),P(title,'Hero'),P(deck,'Deck')])

head('01 / Executive overview','Bank of Baroda<br/>Financial intelligence','Financial performance, peer benchmarking and earnings sensitivity | FY22-FY26 and H1 FY27 | Independent educational case study')
first,last=a.iloc[0],a.iloc[-1]; cagr=((last.net_profit_cr/first.net_profit_cr)**.25-1)*100
kpis=Table([[P('FY26 NET PROFIT','KpiLabel'),P('FY22-FY26 PROFIT CAGR','KpiLabel'),P('FY26 GROSS NPA','KpiLabel')],[P(f'INR {last.net_profit_cr:,.0f} Cr','Kpi'),P(f'{cagr:.2f}%','Kpi'),P(f'{last.gnpa_pct:.2f}%','Kpi')]],colWidths=[169,169,169]); kpis.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),pale),('TOPPADDING',(0,0),(-1,-1),8),('BOTTOMPADDING',(0,0),(-1,-1),7),('LEFTPADDING',(0,0),(-1,-1),10),('VALIGN',(0,0),(-1,-1),'MIDDLE')])); story.append(kpis)
story.append(P('Research question','Head')); story.append(P('How have profitability, asset quality and scale evolved, how does the bank compare with selected public-sector peers, and what is the potential earnings sensitivity to hypothetical adverse conditions?'))
from PIL import Image as PILImage
w,h_img=PILImage.open(O/'dashboard_preview.png').size
im=Image(str(O/'dashboard_preview.png'),width=507,height=507*h_img/w); story.append(im); story.append(Spacer(1,7)); story.append(P('Figure 1. Actual published annual results and peer data; scenario bars are illustrative. Sources S1-S8.','SmallX'))
story.append(P('Management-level interpretation','Head')); story.append(P('<b>Improved asset quality, slower profit momentum.</b> Gross NPA fell 472 bps from FY22 to FY26. FY26 profit rose 2.25% YoY, but operating profit fell 0.54% and annual NIM declined 19 bps against the FY25 comparative.'))
story.append(P('<b>Funding deserves attention.</b> FY26 advances grew 16.21% against 11.99% deposit growth; the calculated credit/deposit ratio increased from 83.59% to 86.74%. Monitor funding and pricing rather than treating loan growth alone as success.'))
story.append(PageBreak())
head('02 / Benchmark and current update','Where does the bank stand?','Compare selected public-sector banks using FY26 data; keep interim periods separate.')
story.append(P('FY26 peer benchmark','Head')); rows=[[r.bank,f'{r.net_profit_cr:,.0f}',f'{r.gnpa_pct:.2f}%',f'{r.nnpa_pct:.2f}%',f'{r.crar_pct:.2f}%'] for r in p.itertuples()]; story.append(table(['Bank','Net profit<br/>(INR Cr)','Gross NPA','Net NPA','CRAR'],rows,[164,100,81,81,81])); story.append(Spacer(1,6)); story.append(P('BoB led the selected group in net profit, not on every risk metric. Canara had the lowest GNPA; PNB had the lowest NNPA and the highest CRAR. This is a metric-by-metric comparison rather than an overall bank ranking. [S5-S8]'))
story.append(P('H1 FY27 update: September 2026','Head')); rows=[]
for lab,col,kind in [('Net profit (INR Cr)','net_profit_cr','amount'),('NII (INR Cr)','net_interest_income_cr','amount'),('Gross NPA','gnpa_pct','rate'),('Net NPA','nnpa_pct','rate')]:
    old,new=h.iloc[0][col],h.iloc[1][col]; change=(new/old-1)*100 if kind=='amount' else (new-old)*100
    rows.append([lab,f'{old:,.0f}' if kind=='amount' else f'{old:.2f}%',f'{new:,.0f}' if kind=='amount' else f'{new:.2f}%',f'{change:+.2f}%' if kind=='amount' else f'{change:+.0f} bps'])
story.append(table(['Metric','H1 FY26','H1 FY27','YoY change'],rows,[200,102,102,103])); story.append(Spacer(1,8)); story.append(P('H1 profit declined despite higher net interest income and improving asset-quality ratios. Investigate tax, exceptional items, provisions and non-interest income before attributing the difference to a sustained deterioration. H1 is not compared directly with FY26 full-year profit. [S9]'))
story.append(P('Questions for further research','Head')); story.append(P('1. What products and funding sources explain the advances/deposit growth gap?<br/>2. How much of margin pressure comes from asset yields versus funding costs?<br/>3. What explains differences in gross and net NPA across peers?<br/>4. Which profit movements are recurring rather than exceptional?'))
story.append(P('Scope note: only public, aggregated financial disclosures were used. The work does not establish causal relationships or imply access to Bank of Baroda internal systems.','SmallX'))
story.append(PageBreak())
head('03 / Risk sensitivity and reproducibility','What if earnings are stressed?','A static pre-tax sensitivity model using reported FY26 financial results; not a forecast or regulatory capital stress test.')
b=s.iloc[0]; story.append(P('Baseline and assumptions','Head')); story.append(P(f'Baseline FY26 PBT = INR {b.baseline_pbt_cr:,.0f} crore. Implied average interest-earning assets = FY26 NII / annual NIM = INR {b.inferred_avg_earning_assets_cr:,.0f} crore. The average gross advances proxy (mean of FY25/FY26 closing balances) is INR {b.avg_gross_advances_proxy_cr:,.0f} crore. [S5-S6]'))
story.append(P('<b>Stressed PBT</b> = baseline PBT - (earning assets x NIM compression bps / 10,000) - (average advances x extra credit cost bps / 10,000).'))
rows=[[r.scenario,f'{r.nim_compression_bps:.0f} / {r.additional_credit_cost_bps:.0f}',f'{r.stressed_pbt_cr:,.0f}',f'{r.pbt_decline_pct:.2f}%'] for r in s.itertuples()]; story.append(table(['Scenario','NIM / credit shock<br/>(bps)','Stressed PBT<br/>(INR Cr)','PBT decline'],rows,[112,142,143,110])); story.append(Spacer(1,8)); story.append(P('The moderate scenario implies approximately INR 17,660 crore of PBT (29.67% lower). Shock magnitudes are illustrative, not estimated probabilities. The model holds balances and other income/expense items fixed; it excludes tax, behavioural responses, recoveries and capital effects.'))
story.append(P('Reproducible workflow','Head')); story.append(P('Public-source CSVs → pandas validation and KPI calculations → SQLite business queries → formula-driven Excel model and interactive Plotly dashboard → executive report. Automated checks cover source IDs, unique keys, SQL/Python agreement and zero-shock/monotonic scenario behaviour.'))
story.append(P('Data reconciliation','Head')); story.append(P('Later comparative disclosures are used for FY24 deposits (1,335,136 crore) and FY25 NII/NIM (46,518 crore; 3.08%). Original reported figures differ; see the source register. FY22 CRAR uses the revised May 2022 presentation. PNB balances are approximate. H1 FY26 NIM and ROA are left missing, not imputed.'))
story.append(PageBreak())
head('04 / Sources','Source register','Public issuer disclosures; hyperlinks open the original files. Page references and reconciliation notes are also in data/sources.csv.')
for r in sources.itertuples():
    url=escape(r.url,{'"':'&quot;'})
    story.append(P(f'<b>{r.source_id} | {escape(r.issuer)}</b> - <link href="{url}" color="#13857D">{escape(r.document)}</link> (PDF page {r.page}; {r.publication_date})'))
    story.append(P(escape(str(r.notes)),'SmallX'))
story.append(P('Definitions','Head')); story.append(P('<b>NPA:</b> non-performing asset. <b>NII:</b> net interest income. <b>NIM:</b> net interest margin. <b>CRAR:</b> capital to risk-weighted assets ratio. <b>PBT:</b> profit before tax. <b>bps:</b> basis points (100 bps = 1 percentage point). <b>H1:</b> first half of the financial year.','SmallX'))

def footer(c,doc):
    w,hh=A4; c.setStrokeColor(line); c.line(44,40,w-44,40); c.setFont('Helvetica',8); c.setFillColor(gray); c.drawString(44,27,'Independent banking analytics case study | Public data through Sep 2026'); c.drawRightString(w-44,27,f'{doc.page:02d}')
SimpleDocTemplate(str(O/'project_report.pdf'),pagesize=A4,leftMargin=44,rightMargin=44,topMargin=40,bottomMargin=53,title='Bank of Baroda Financial Intelligence',author='Independent educational case study').build(story,onFirstPage=footer,onLaterPages=footer)
