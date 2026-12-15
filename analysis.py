"""Independent banking analytics case study. Run from any working directory.
Inputs: publicly reported financial data (INR crore, percentage-point units).
Outputs: CSVs, SQLite, PNG dashboard, standalone HTML dashboard, Excel model.
"""
from pathlib import Path
import sqlite3
import json
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.chart import LineChart, BarChart, Reference
from openpyxl.comments import Comment
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo

ROOT = Path(__file__).resolve().parent
DATA, OUT = ROOT/'data', ROOT/'outputs'
OUT.mkdir(exist_ok=True)
NAVY, ORANGE, TEAL, GRAY, LIGHT = '#172F44', '#DB681E', '#13857D', '#647587', '#F2F6F8'


def load_data():
    annual = pd.read_csv(DATA/'bob_annual.csv').sort_values('fiscal_year').reset_index(drop=True)
    peers = pd.read_csv(DATA/'peer_fy26.csv')
    half = pd.read_csv(DATA/'bob_half_year.csv')
    sources = pd.read_csv(DATA/'sources.csv')
    assert annual.fiscal_year.tolist() == list(range(2022, 2027))
    assert annual.fiscal_year.is_unique and peers.bank.is_unique and half.period.is_unique
    assert annual.drop(columns=['source_ids']).notna().all().all()
    assert (annual.gnpa_pct >= annual.nnpa_pct).all() and (peers.gnpa_pct >= peers.nnpa_pct).all()
    assert (annual[['net_profit_cr','global_advances_cr','global_deposits_cr','nim_pct']] > 0).all().all()
    ids = set(sources.source_id)
    for frame in (annual, peers, half):
        assert all(set(v.split(';')) <= ids for v in frame.source_ids)
    # H1 FY26 NIM and ROA are deliberately missing, not imputed.
    return annual, peers, half, sources


def analyse(annual, peers):
    a = annual.copy()
    a['global_business_cr'] = a.global_deposits_cr + a.global_advances_cr
    a['credit_deposit_pct'] = 100*a.global_advances_cr/a.global_deposits_cr
    for field, name in [('net_profit_cr','profit_yoy_pct'),('net_interest_income_cr','nii_yoy_pct'),('global_deposits_cr','deposit_yoy_pct'),('global_advances_cr','advance_yoy_pct')]:
        a[name] = a[field].pct_change()*100
    a['gnpa_change_bps'] = a.gnpa_pct.diff()*100
    a['nim_change_bps'] = a.nim_pct.diff()*100
    p = peers.copy()
    p['credit_deposit_pct'] = 100*p.global_advances_cr/p.global_deposits_cr
    p['profit_rank'] = p.net_profit_cr.rank(ascending=False,method='min').astype(int)
    p['gnpa_rank'] = p.gnpa_pct.rank(ascending=True,method='min').astype(int)
    return a, p


def stress_test(annual, nim_bps, credit_bps):
    """Static one-year PBT sensitivity, not a forecast or regulatory capital test."""
    if nim_bps < 0 or credit_bps < 0:
        raise ValueError('Adverse shock magnitudes must be nonnegative.')
    last, prior = annual.iloc[-1], annual.iloc[-2]
    earning_assets = last.net_interest_income_cr/(last.nim_pct/100)
    avg_advances = (last.global_advances_cr+prior.global_advances_cr)/2
    nii_loss = earning_assets*nim_bps/10000
    provision_increase = avg_advances*credit_bps/10000
    stressed_pbt = last.profit_before_tax_cr - nii_loss - provision_increase
    return dict(nim_compression_bps=nim_bps,additional_credit_cost_bps=credit_bps,
                inferred_avg_earning_assets_cr=earning_assets,avg_gross_advances_proxy_cr=avg_advances,
                baseline_pbt_cr=last.profit_before_tax_cr,nii_loss_cr=nii_loss,
                additional_provisions_cr=provision_increase,stressed_pbt_cr=stressed_pbt,
                pbt_decline_pct=100*(last.profit_before_tax_cr-stressed_pbt)/last.profit_before_tax_cr)


def scenarios(annual):
    settings = [('Base',0,0),('Mild',10,10),('Moderate',25,25),('Severe',50,50)]
    return pd.DataFrame([dict(scenario=n,**stress_test(annual,x,y)) for n,x,y in settings])


def run_sql(a,p,h,s,source):
    db=OUT/'banking_analytics.sqlite'
    with sqlite3.connect(db) as conn:
        for name,df in [('bob_annual',a),('peer_fy26',p),('bob_half_year',h),('scenarios',s),('sources',source)]:
            df.to_sql(name,conn,if_exists='replace',index=False)
        queries=[x.strip() for x in (ROOT/'queries.sql').read_text().split(';') if x.strip()]
        # SQL file comments avoid semicolons; execute and save each query.
        for i,q in enumerate(queries,1):
            pd.read_sql_query(q,conn).to_csv(OUT/f'sql_query_{i}.csv',index=False)
    # Cross-check SQL against Python calculations.
    sql=pd.read_csv(OUT/'sql_query_1.csv')
    assert np.allclose(sql.profit_yoy_pct[1:],a.profit_yoy_pct[1:],atol=.011)
    assert np.allclose(sql.gnpa_change_bps[1:],a.gnpa_change_bps[1:],atol=.01)


def chart_image(a,p,s,h):
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.titleweight':'bold','axes.titlecolor':NAVY,'xtick.color':GRAY,'ytick.color':GRAY,'axes.labelcolor':GRAY})
    fig,axes=plt.subplots(2,3,figsize=(15.5,8.4),facecolor=LIGHT)
    fig.subplots_adjust(left=.065,right=.975,top=.75,bottom=.10,hspace=.47,wspace=.30)
    fig.text(.055,.94,'BANKING FINANCIAL INTELLIGENCE',color=NAVY,weight='bold',fontsize=24)
    fig.text(.055,.895,'Bank of Baroda | FY22-FY26 • FY26 peers • illustrative pre-tax stress test',color=GRAY,fontsize=12)
    curr=a.iloc[-1]
    fig.text(.055,.83,f'FY26 NET PROFIT  INR {curr.net_profit_cr:,.0f} Cr',color=NAVY,weight='bold',fontsize=12)
    fig.text(.37,.83,f'GROSS NPA  {curr.gnpa_pct:.2f}%',color=TEAL,weight='bold',fontsize=12)
    fig.text(.64,.83,f'NET INTEREST MARGIN  {curr.nim_pct:.2f}%',color=ORANGE,weight='bold',fontsize=12)
    years=['FY'+str(y)[-2:] for y in a.fiscal_year]
    for ax in axes.flat:
        ax.set_facecolor('white'); ax.grid(axis='y',alpha=.20); ax.set_axisbelow(True)
    ax=axes[0,0]; ax.bar(years,a.net_profit_cr,color=ORANGE); ax.set_title('01  Net profit | INR crore',loc='left',pad=12); ax.yaxis.set_major_formatter(FuncFormatter(lambda x,_:f'{x/1000:.0f}k'))
    for i,v in enumerate(a.net_profit_cr): ax.text(i,v+320,f'{v:,}',ha='center',fontsize=8,color=NAVY)
    ax.set_ylim(0,24000)
    ax=axes[0,1]; ax.plot(years,a.gnpa_pct,'o-',color=ORANGE,label='Gross NPA',lw=2.6); ax.plot(years,a.nnpa_pct,'o-',color=TEAL,label='Net NPA',lw=2.3); ax.set_title('02  Asset quality | %',loc='left',pad=12); ax.legend(frameon=False,fontsize=9); ax.set_ylim(0,7.5)
    ax=axes[0,2]; ax.plot(years,a.nim_pct,'o-',color=TEAL,lw=2.5); ax.set_title('03  Net interest margin | %',loc='left',pad=12); ax.set_ylim(2.6,3.5)
    ax=axes[1,0]; ax.plot(years,a.global_deposits_cr/1e5,'o-',color=NAVY,label='Deposits',lw=2.4); ax.plot(years,a.global_advances_cr/1e5,'o-',color=TEAL,label='Advances',lw=2.4); ax.set_title('04  Business size | INR lakh crore',loc='left',pad=12); ax.legend(frameon=False,fontsize=9); ax.set_ylim(0,19)
    ax=axes[1,1]; labels=['BoB','PNB','Canara']; vals=p.gnpa_pct.tolist(); ax.bar(labels,vals,color=[ORANGE,GRAY,TEAL]); ax.set_title('05  Peer gross NPA | FY26 %',loc='left',pad=12); ax.set_ylim(0,3.5)
    for i,v in enumerate(vals): ax.text(i,v+.06,f'{v:.2f}%',ha='center',fontsize=9)
    ax=axes[1,2]; ax.bar(s.scenario,s.stressed_pbt_cr,color=[TEAL,'#799DAB','#E7A764',ORANGE]); ax.set_title('06  PBT sensitivity | INR crore',loc='left',pad=12); ax.yaxis.set_major_formatter(FuncFormatter(lambda x,_:f'{x/1000:.0f}k')); ax.set_ylim(0,29000)
    for i,v in enumerate(s.stressed_pbt_cr): ax.text(i,v+400,f'{v:,.0f}',ha='center',fontsize=8)
    fig.text(.055,.035,'Public investor disclosures | Figures in INR crore unless stated | Scenarios: 0/10/25/50 bps on both NIM and credit cost; not forecasts.',color=GRAY,fontsize=9)
    fig.savefig(OUT/'dashboard_preview.png',dpi=160,bbox_inches='tight',facecolor=LIGHT); plt.close(fig)


def html_dashboard(a,p,h,s):
    y=['FY'+str(z)[-2:] for z in a.fiscal_year]
    figs=[]
    def finish(fig,title,ytitle,zero=False):
        fig.update_layout(title=dict(text=title,x=.03,font=dict(size=17,color=NAVY)),font=dict(family='Arial',color=NAVY),height=310,margin=dict(l=50,r=20,t=56,b=42),paper_bgcolor='white',plot_bgcolor='white',legend=dict(orientation='h',y=-.19),hovermode='closest')
        fig.update_yaxes(title_text=ytitle,gridcolor='#E4E9ED',rangemode='tozero' if zero else 'normal'); fig.update_xaxes(showgrid=False)
        figs.append(fig)
    f=go.Figure(go.Bar(x=y,y=a.net_profit_cr,marker_color=ORANGE,text=a.net_profit_cr.map(lambda z:f'{z:,}'),textposition='outside',cliponaxis=False)); finish(f,'Net profit','INR crore',True); f.update_yaxes(range=[0,24000])
    f=go.Figure([go.Scatter(x=y,y=a.gnpa_pct,name='Gross NPA',mode='lines+markers',line=dict(color=ORANGE,width=3)),go.Scatter(x=y,y=a.nnpa_pct,name='Net NPA',mode='lines+markers',line=dict(color=TEAL,width=3))]); finish(f,'Asset quality','Percent',True)
    f=go.Figure(go.Scatter(x=y,y=a.nim_pct,mode='lines+markers',line=dict(color=TEAL,width=3),text=a.nim_pct)); finish(f,'Net interest margin','Percent')
    f=go.Figure([go.Scatter(x=y,y=a.global_deposits_cr/1e5,name='Deposits',mode='lines+markers',line=dict(color=NAVY,width=3)),go.Scatter(x=y,y=a.global_advances_cr/1e5,name='Advances',mode='lines+markers',line=dict(color=TEAL,width=3))]); finish(f,'Business size','INR lakh crore',True)
    f=go.Figure(go.Bar(x=['BoB','PNB','Canara'],y=p.net_profit_cr,marker_color=[ORANGE,GRAY,TEAL],text=p.net_profit_cr.map(lambda z:f'{z:,}'),textposition='outside',cliponaxis=False)); finish(f,'FY26 peer net profit','INR crore',True); f.update_yaxes(range=[0,24000])
    f=go.Figure([go.Bar(x=['BoB','PNB','Canara'],y=p.gnpa_pct,name='Gross NPA',marker_color=ORANGE),go.Bar(x=['BoB','PNB','Canara'],y=p.nnpa_pct,name='Net NPA',marker_color=TEAL)]); finish(f,'FY26 peer asset quality','Percent',True)
    parts=[f.to_html(full_html=False,include_plotlyjs=True if i==0 else False,config={'displaylogo':False,'responsive':True}) for i,f in enumerate(figs)]
    base=s.iloc[0]; prev,cur=h.iloc[0],h.iloc[1]; a0,a1=a.iloc[0],a.iloc[-1]
    kpis=[('FY26 net profit',f'INR {a1.net_profit_cr:,.0f} Cr'),('Gross NPA',f'{a1.gnpa_pct:.2f}%'),('Net interest margin',f'{a1.nim_pct:.2f}%'),('Credit/deposit ratio',f'{a1.credit_deposit_pct:.1f}%')]
    cards=''.join(f'<div class="card"><small>{n}</small><strong>{v}</strong></div>' for n,v in kpis)
    hrows=''.join(f'<tr><td>{name}</td><td>{old:,.2f}</td><td>{new:,.2f}</td></tr>' for name,old,new in [('Net profit (INR crore)',prev.net_profit_cr,cur.net_profit_cr),('Net interest income (INR crore)',prev.net_interest_income_cr,cur.net_interest_income_cr),('Gross NPA (%)',prev.gnpa_pct,cur.gnpa_pct),('Net NPA (%)',prev.nnpa_pct,cur.nnpa_pct)])
    src=pd.read_csv(DATA/'sources.csv'); refs=''.join(f'<li><a href="{r.url}">{r.source_id} — {r.issuer}: {r.document}</a></li>' for r in src.itertuples())
    html=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>BoB financial intelligence</title><style>
    *{{box-sizing:border-box}}body{{margin:0;background:#f2f6f8;color:#172f44;font:15px Arial,sans-serif}}main{{max-width:1400px;margin:auto;padding:32px 24px}}header{{border-left:6px solid #db681e;padding-left:18px;margin-bottom:22px}}h1{{font-size:32px;margin:8px 0}}h2{{margin:30px 0 12px}}p,small{{color:#647587;line-height:1.5}}.grid{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}}.kpis{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}}.card,.plot,.panel{{background:white;border:1px solid #dfe7ec;border-radius:12px;padding:18px}}.card strong{{display:block;font-size:25px;margin-top:10px}}.plot{{padding:4px}}.controls{{display:grid;grid-template-columns:1fr 1fr;gap:20px}}input[type=range]{{width:100%;accent-color:#13857d}}table{{width:100%;border-collapse:collapse}}td,th{{padding:10px;border-bottom:1px solid #dfe7ec;text-align:right}}td:first-child,th:first-child{{text-align:left}}a{{color:#126d76}}.result{{font-size:30px;color:#13857d;font-weight:bold}}.tag{{font-size:12px;letter-spacing:1px;color:#db681e;font-weight:bold}}@media(max-width:750px){{.grid,.controls{{grid-template-columns:1fr}}.kpis{{grid-template-columns:1fr 1fr}}h1{{font-size:25px}}}}
    </style></head><body><main><header><div class="tag">INDEPENDENT ANALYTICS CASE STUDY</div><h1>Bank of Baroda financial intelligence</h1><p>FY22–FY26 annual analysis · FY26 public-sector peer benchmark · H1 FY27 update</p></header><div class="kpis">{cards}</div><h2>Performance &amp; peer comparisons</h2><div class="grid">{''.join(f'<div class="plot">{z}</div>' for z in parts)}</div>
    <h2>Interactive earnings sensitivity</h2><div class="panel"><p>FY26 baseline pre-tax profit: INR {base.baseline_pbt_cr:,.0f} crore. Adjust hypothetical adverse shocks below. These are simplified static sensitivities, not forecasts or a regulatory capital test.</p><div class="controls"><div><label for="nim">NIM compression: <b id="nimLabel">25</b> bps</label><input id="nim" type="range" min="0" max="100" step="5" value="25"></div><div><label for="credit">Additional credit cost: <b id="creditLabel">25</b> bps</label><input id="credit" type="range" min="0" max="100" step="5" value="25"></div></div><p>Stressed pre-tax profit</p><div id="result" class="result" aria-live="polite"></div><p id="detail"></p><small>Model: base PBT − inferred earning assets × NIM shock/10,000 − average gross advances proxy × credit-cost shock/10,000. All other variables fixed.</small></div>
    <h2>Latest half-year comparison</h2><div class="panel"><table><thead><tr><th>Metric</th><th>H1 FY26</th><th>H1 FY27</th></tr></thead><tbody>{hrows}</tbody></table><p>H1 results are compared only with H1 results. The annual dashboard ends in March 2026.</p></div><h2>Sources &amp; methodology</h2><div class="panel"><p>Figures manually transcribed from public bank disclosures, with later comparative figures used for FY24 deposits and FY25 NII/NIM. PNB balances are approximate. No customer-level or confidential data.</p><ul>{refs}</ul></div></main><script>const base={base.baseline_pbt_cr}, assets={base.inferred_avg_earning_assets_cr}, loans={base.avg_gross_advances_proxy_cr};const fmt=n=>n.toLocaleString('en-IN',{{maximumFractionDigits:0}});function update(){{let n=+document.getElementById('nim').value,c=+document.getElementById('credit').value;document.getElementById('nimLabel').textContent=n;document.getElementById('creditLabel').textContent=c;let l=assets*n/10000,p=loans*c/10000,r=base-l-p;document.getElementById('result').textContent='INR '+fmt(r)+' crore';document.getElementById('detail').textContent='NII loss: '+fmt(l)+' crore | Additional provisions: '+fmt(p)+' crore | PBT decline: '+((base-r)/base*100).toFixed(1)+'%';}}document.querySelectorAll('input').forEach(x=>x.addEventListener('input',update));update();</script></body></html>'''
    (OUT/'dashboard.html').write_text(html,encoding='utf-8')


def excel_model(a,p,h,s,sources):
    wb=Workbook(); overview=wb.active; overview.title='Overview'
    fill=lambda x:PatternFill('solid',fgColor=x.lstrip('#'))
    dark=NAVY[1:]; teal=TEAL[1:]; green='16714C'; gray='657687'; orange=ORANGE[1:]; blue='2164B5'
    num='#,##0;[Red](#,##0);"-"'; pct='0.00%;[Red](0.00%);"-"'; bps='0;[Red](0);"-"'
    cache={}
    def formula(ws,cell,expr,value,fmt=None):
        ws[cell]=expr; ws[cell].font=Font(color='000000',name='Calibri',size=11)
        if fmt: ws[cell].number_format=fmt
        cache.setdefault(ws.title,{})[cell]=float(value)
    def header(ws, row, names):
        for i,n in enumerate(names,1):
            c=ws.cell(row,i,n); c.fill=fill(NAVY); c.font=Font(bold=True,color='FFFFFF',name='Calibri',size=10); c.alignment=Alignment(wrap_text=True,vertical='center')
        ws.row_dimensions[row].height=34
    def title(ws,text,subtitle,cols):
        ws.sheet_view.showGridLines=False; ws.merge_cells(start_row=1,start_column=1,end_row=1,end_column=cols)
        ws.cell(1,1,text).font=Font(name='Calibri',size=19,bold=True,color='FFFFFF'); ws.cell(1,1).fill=fill(NAVY); ws.row_dimensions[1].height=32
        ws.merge_cells(start_row=2,start_column=1,end_row=2,end_column=cols); ws.cell(2,1,subtitle).font=Font(color=gray,italic=True,size=10); ws.cell(2,1).alignment=Alignment(wrap_text=True); ws.row_dimensions[2].height=27
    def put(ws,r,c,v,kind='num',fmt=None):
        if pd.isna(v): v=None
        cell=ws.cell(r,c,v); cell.font=Font(name='Calibri',color=green if kind=='num' else gray,size=11); cell.alignment=Alignment(vertical='center',wrap_text=kind=='text');
        if fmt: cell.number_format=fmt
        if r%2==0: cell.fill=fill('F2F6F8')
    def widths(ws,arr):
        for i,w in enumerate(arr,1): ws.column_dimensions[get_column_letter(i)].width=w
    annual=wb.create_sheet('Annual'); title(annual,'01 | Bank of Baroda annual data','Standalone bank-level financials. Currency: INR crore. Rates stored as decimal percentages. Green = imported; black = formula.',20)
    headers=['FY','Net profit','NII','Operating profit','PBT','Deposits','Gross advances','Gross NPA','Net NPA','NIM','ROA','CRAR','Total business','Credit/deposit','Profit YoY','Deposit YoY','Advance YoY','GNPA move (bps)','NIM move (bps)','Source IDs']
    header(annual,4,headers); widths(annual,[9,15,15,16,15,16,16,13,13,12,12,12,16,15,13,13,13,15,15,19]); annual.freeze_panes='B5'; annual.auto_filter.ref='A4:T9'
    smap=sources.set_index('source_id').url.to_dict()
    for ix,r in a.iterrows():
        k=ix+5
        vals=[r.fiscal_year,r.net_profit_cr,r.net_interest_income_cr,r.operating_profit_cr,r.profit_before_tax_cr,r.global_deposits_cr,r.global_advances_cr]+[r[z]/100 for z in ['gnpa_pct','nnpa_pct','nim_pct','roa_pct','crar_pct']]
        for j,v in enumerate(vals,1):
            put(annual,k,j,int(v) if j==1 else float(v),fmt=('0' if j==1 else num if j<=7 else pct)); annual.cell(k,j).comment=Comment('\n'.join(smap[x] for x in r.source_ids.split(';')),'Source')
        formula(annual,f'M{k}',f'=F{k}+G{k}',r.global_business_cr,num); formula(annual,f'N{k}',f'=G{k}/F{k}',r.credit_deposit_pct/100,pct)
        if ix:
            for col,raw,metric in [('O','B','profit_yoy_pct'),('P','F','deposit_yoy_pct'),('Q','G','advance_yoy_pct')]: formula(annual,f'{col}{k}',f'={raw}{k}/{raw}{k-1}-1',r[metric]/100,pct)
            formula(annual,f'R{k}',f'=(H{k}-H{k-1})*10000',r.gnpa_change_bps,bps); formula(annual,f'S{k}',f'=(J{k}-J{k-1})*10000',r.nim_change_bps,bps)
        put(annual,k,20,r.source_ids,'text'); annual.row_dimensions[k].height=24
    peer=wb.create_sheet('Peers'); title(peer,'02 | FY26 public-sector peer benchmark','All values at March 2026 or FY26. PNB deposit/advance amounts are rounded from reported lakh crore.',11)
    header(peer,4,['Bank','Net profit','Operating profit','Gross NPA','Net NPA','CRAR','Deposits','Advances','Credit/deposit','Source IDs','Precision note']); widths(peer,[25,16,17,13,13,13,16,16,15,15,53]); peer.freeze_panes='B5'
    for ix,r in p.iterrows():
        k=ix+5
        for j,v in enumerate([r.bank,r.net_profit_cr,r.operating_profit_cr,r.gnpa_pct/100,r.nnpa_pct/100,r.crar_pct/100,r.global_deposits_cr,r.global_advances_cr],1): put(peer,k,j,v,'text' if j==1 else 'num',pct if 4<=j<=6 else num if j>1 else None)
        formula(peer,f'I{k}',f'=H{k}/G{k}',r.credit_deposit_pct/100,pct); put(peer,k,10,r.source_ids,'text'); put(peer,k,11,r.precision_note,'text'); peer.row_dimensions[k].height=37
    half=wb.create_sheet('H1 Update'); title(half,'03 | Half-year update','H1 FY26 vs H1 FY27 only. Blank rates are unavailable on the selected source page, not zero.',12)
    header(half,4,['Period','Net profit','NII','Operating profit','Deposits','Advances','GNPA','NNPA','NIM','ROA','CRAR','Source IDs']); widths(half,[16,15,15,17,16,16,12,12,12,12,12,15]); half.freeze_panes='B5'
    for ix,r in h.iterrows():
        k=ix+5
        for j,v in enumerate([r.period,r.net_profit_cr,r.net_interest_income_cr,r.operating_profit_cr,r.global_deposits_cr,r.global_advances_cr,r.gnpa_pct/100,r.nnpa_pct/100,r.nim_pct/100,r.roa_pct/100,r.crar_pct/100,r.source_ids],1): put(half,k,j,v,'text' if j in (1,12) else 'num',pct if 7<=j<=11 else num if 2<=j<=6 else None)
    half['A8']='H1 profit YoY'; formula(half,'B8','=B6/B5-1',h.iloc[1].net_profit_cr/h.iloc[0].net_profit_cr-1,pct)
    half['A9']='H1 NII YoY'; formula(half,'B9','=C6/C5-1',h.iloc[1].net_interest_income_cr/h.iloc[0].net_interest_income_cr-1,pct)
    half['A10']='GNPA move (bps)'; formula(half,'B10','=(G6-G5)*10000',(h.iloc[1].gnpa_pct-h.iloc[0].gnpa_pct)*100,bps)
    stress=wb.create_sheet('Stress Model'); title(stress,'04 | FY26 pre-tax earnings sensitivity','Illustrative static scenario, not a regulatory stress test. Edit the two blue inputs (basis points). INR crore.',7); widths(stress,[39,20,22,20,20,20,22]); base=s.iloc[0]
    header(stress,4,['Model parameter','Value','Unit','Explanation','','',''])
    labels=[('Reported FY26 profit before tax','INR crore','Reported annual PBT.'),('Implied average earning assets','INR crore','NII divided by annual NIM; estimated.'),('Average gross advances proxy','INR crore','Mean of FY25/FY26 end-period balances.'),('NIM compression','bps','Hypothetical adverse input.'),('Additional credit cost','bps','Hypothetical adverse input.'),('Estimated NII loss','INR crore','Earning assets times NIM shock / 10,000.'),('Additional provisions','INR crore','Average advances times credit shock / 10,000.'),('Stressed profit before tax','INR crore','Baseline PBT less both losses.'),('PBT decline','%','Reduction relative to baseline.')]
    for i,(label,unit,note) in enumerate(labels,5):
        stress.cell(i,1,label); stress.cell(i,3,unit); stress.merge_cells(start_row=i,start_column=4,end_row=i,end_column=7); stress.cell(i,4,note).alignment=Alignment(wrap_text=True); stress.cell(i,4).font=Font(color=gray,size=10); stress.row_dimensions[i].height=24
    mod=stress_test(a,25,25)
    formula(stress,'B5',"='Annual'!E9",base.baseline_pbt_cr,num); formula(stress,'B6',"='Annual'!C9/'Annual'!J9",base.inferred_avg_earning_assets_cr,num); formula(stress,'B7',"=AVERAGE('Annual'!G8:G9)",base.avg_gross_advances_proxy_cr,num)
    for row in (8,9): stress.cell(row,2,25).font=Font(color=blue,bold=True); stress.cell(row,2).fill=fill('E4EFFB'); stress.cell(row,2).number_format=bps
    dv=DataValidation(type='whole',operator='between',formula1=0,formula2=100,allow_blank=False); dv.showErrorMessage=True; dv.error='Enter an integer between 0 and 100 basis points.'; stress.add_data_validation(dv); dv.add('B8:B9')
    for addr,expr,val,fmt in [('B10','=B6*B8/10000',mod['nii_loss_cr'],num),('B11','=B7*B9/10000',mod['additional_provisions_cr'],num),('B12','=B5-B10-B11',mod['stressed_pbt_cr'],num),('B13','=1-B12/B5',mod['pbt_decline_pct']/100,pct)]: formula(stress,addr,expr,val,fmt)
    for c in ('A12','B12','A13','B13'): stress[c].fill=fill('DCEEEB'); stress[c].font=Font(bold=True,color=dark)
    header(stress,16,['Scenario','NIM shock (bps)','Credit shock (bps)','NII loss','Extra provisions','Stressed PBT','PBT decline'])
    for ix,r in s.iterrows():
        k=17+ix
        for j,v in enumerate([r.scenario,r.nim_compression_bps,r.additional_credit_cost_bps],1): stress.cell(k,j,v).font=Font(color=blue if j>1 else gray)
        for c,expr,val,fmt in [('D',f'=$B$6*B{k}/10000',r.nii_loss_cr,num),('E',f'=$B$7*C{k}/10000',r.additional_provisions_cr,num),('F',f'=$B$5-D{k}-E{k}',r.stressed_pbt_cr,num),('G',f'=1-F{k}/$B$5',r.pbt_decline_pct/100,pct)]: formula(stress,f'{c}{k}',expr,val,fmt)
    stress.merge_cells('A22:G22'); stress['A22']='Assumptions: no balance growth, tax, repricing response or capital effects; shocks are chosen, not estimated.'; stress['A22'].alignment=Alignment(wrap_text=True); stress['A22'].font=Font(color=orange,italic=True); stress.row_dimensions[22].height=29
    src=wb.create_sheet('Sources'); title(src,'05 | Source register','Official issuer releases and NSE-hosted filings. Source ID joins to input rows. Dates refer to publication.',7); header(src,4,['ID','Issuer','Document','PDF page','Published','URL','Notes']); widths(src,[9,24,39,12,16,90,62]); src.freeze_panes='A5'
    for i,r in sources.iterrows():
        for j,v in enumerate(r.tolist(),1): put(src,i+5,j,v,'text');
        src.cell(i+5,6).hyperlink=r.url; src.cell(i+5,6).font=Font(color=blue,underline='single',size=10); src.row_dimensions[i+5].height=44
    title(overview,'BANK OF BARODA | Financial intelligence','Independent educational research • FY22–FY26 • peer benchmark • H1 FY27 update',12); widths(overview,[15]*12)
    # Linked headline KPIs.
    for col,label,expr,val,fmt in [(1,'FY26 net profit (Cr)',"='Annual'!B9",a.iloc[-1].net_profit_cr,num),(4,'FY26 gross NPA',"='Annual'!H9",a.iloc[-1].gnpa_pct/100,pct),(7,'FY26 NIM',"='Annual'!J9",a.iloc[-1].nim_pct/100,pct),(10,'FY26 advances YoY',"='Annual'!Q9",a.iloc[-1].advance_yoy_pct/100,pct)]:
        overview.merge_cells(start_row=4,start_column=col,end_row=4,end_column=col+2); overview.cell(4,col,label).font=Font(color='FFFFFF',bold=True,size=11); overview.cell(4,col).fill=fill(TEAL)
        overview.merge_cells(start_row=5,start_column=col,end_row=5,end_column=col+2); addr=f'{get_column_letter(col)}5'; formula(overview,addr,expr,val,fmt); overview[addr].font=Font(size=21,bold=True,color=dark); overview[addr].fill=fill('DCEEEB')
    overview.row_dimensions[4].height=23; overview.row_dimensions[5].height=36
    overview.merge_cells('A7:L7'); overview['A7']='Use Annual and Peers for sourced data, H1 Update for recent results, and Stress Model to edit assumptions.'; overview['A7'].font=Font(color=gray,italic=True); overview['A7'].alignment=Alignment(wrap_text=True); overview.row_dimensions[7].height=25
    def chart(typ,title,ws,mincol,maxcol,anchor,cats,ytitle):
        ch=typ(); ch.title=title; ch.y_axis.title=ytitle; ch.add_data(Reference(ws,min_col=mincol,max_col=maxcol,min_row=4,max_row=9),titles_from_data=True); ch.set_categories(cats); ch.height=8; ch.width=15.0
        if mincol==maxcol: ch.legend=None
        if typ is LineChart:
            for ser,color in zip(ch.series,[orange,teal]): ser.graphicalProperties.line.solidFill=color; ser.graphicalProperties.line.width=28000
        else: ch.series[0].graphicalProperties.solidFill=orange
        overview.add_chart(ch,anchor)
    cats=Reference(annual,min_col=1,min_row=5,max_row=9); chart(BarChart,'Annual net profit',annual,2,2,'A9',cats,'INR crore'); chart(LineChart,'Asset quality',annual,8,9,'G9',cats,'%'); chart(LineChart,'Global business growth',annual,6,7,'A25',cats,'INR crore'); chart(LineChart,'Net interest margin',annual,10,10,'G25',cats,'%')
    # Use percentage chart number format for percentage-point labels.
    for ch in (overview._charts[1],overview._charts[3]): ch.y_axis.numFmt='0.0%'
    wb.save(OUT/'financial_model.xlsx')
    # Populate standards-compatible cached numeric formula results without altering chart objects.
    # Cache values were calculated using the same input data in Python; Excel recalculates on open.
    import zipfile, xml.etree.ElementTree as ET, os
    path=OUT/'financial_model.xlsx'; tmp=OUT/'_cached.xlsx'; ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            blob=zin.read(item.filename)
            if item.filename.startswith('xl/worksheets/sheet') and item.filename.endswith('.xml'):
                idx=int(item.filename.split('sheet')[-1].split('.')[0])-1; name=wb.sheetnames[idx]
                if name in cache:
                    root=ET.fromstring(blob)
                    for cell in root.findall('.//m:c',ns):
                        addr=cell.attrib.get('r')
                        if addr in cache[name]:
                            v=cell.find('m:v',ns)
                            if v is None: v=ET.SubElement(cell,'{'+ns['m']+'}v')
                            v.text=str(cache[name][addr])
                    blob=ET.tostring(root,encoding='utf-8',xml_declaration=True)
            zout.writestr(item,blob)
    os.replace(tmp,path)
    checked=load_workbook(path,data_only=True)
    assert abs(checked['Stress Model']['B12'].value-mod['stressed_pbt_cr'])<1e-6
    assert abs(checked['Annual']['O9'].value-a.iloc[-1].profit_yoy_pct/100)<1e-9


def main():
    annual,peers,h,sources=load_data(); a,p=analyse(annual,peers); s=scenarios(a)
    assert abs(s.iloc[0].stressed_pbt_cr-a.iloc[-1].profit_before_tax_cr)<1e-9
    assert s.stressed_pbt_cr.is_monotonic_decreasing
    a.to_csv(OUT/'annual_metrics.csv',index=False,float_format='%.6f'); p.to_csv(OUT/'peer_metrics.csv',index=False,float_format='%.6f'); s.to_csv(OUT/'stress_scenarios.csv',index=False,float_format='%.6f')
    run_sql(a,p,h,s,sources); chart_image(a,p,s,h); html_dashboard(a,p,h,s); excel_model(a,p,h,s,sources)
    first,last=a.iloc[0],a.iloc[-1]; prior=a.iloc[-2]
    print(f'FY22-FY26 net profit CAGR: {((last.net_profit_cr/first.net_profit_cr)**.25-1)*100:.2f}%')
    print(f'FY22-FY26 gross NPA change: {(last.gnpa_pct-first.gnpa_pct)*100:.0f} bps')
    print(f'FY26 net profit YoY: {last.profit_yoy_pct:.2f}% | advances YoY: {last.advance_yoy_pct:.2f}% | deposits YoY: {last.deposit_yoy_pct:.2f}%')
    print(s[['scenario','stressed_pbt_cr','pbt_decline_pct']].to_string(index=False))
    print('Validation passed: unique keys, source IDs, accounting input checks, SQL/Python consistency, monotonic shocks, workbook caches.')

if __name__=='__main__': main()
