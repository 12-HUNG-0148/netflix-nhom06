import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from data_processing import load_data, filter_titles, metrics, period_analysis
from html import escape

st.set_page_config(page_title='Netflix | Content Intelligence', page_icon='🎬', layout='wide', initial_sidebar_state='expanded')
RED, TEAL, BLUE, NAVY = '#B84C58', '#287D83', '#557D9D', '#203449'
MUTED, GRID = '#64748B', '#E4EAF0'
COLORS = {'Movie': RED, 'TV Show': TEAL}
CONFIG = {'displaylogo': False, 'responsive': True, 'modeBarButtonsToRemove': ['select2d','lasso2d']}

# Light-first: theme Plotly is explicit, not inherited from the Streamlit theme.
st.markdown('''<style>
:root {color-scheme:light;}
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {background:#F5F7FA;color:#203449;}
[data-testid="stHeader"] {background:rgba(245,247,250,.96);}
[data-testid="stSidebar"] {background:#FFFFFF;border-right:1px solid #E4EAF0;}
[data-testid="stSidebar"] .stMarkdown p {color:#526477;}
.block-container {max-width:1530px;padding:2rem 2.2rem 2rem;}
[data-testid="stVerticalBlockBorderWrapper"] {border-color:#E1E7EE;border-radius:13px;background:white;}
[data-testid="stTabs"] [role="tablist"] {gap:1.2rem;border-bottom:1px solid #DCE4EC;}
[data-testid="stTabs"] button[role="tab"] {font-weight:650;color:#526477;padding:12px 4px;}
[data-testid="stTabs"] button[aria-selected="true"] {color:#A93849;}
[data-testid="stTabs"] [data-baseweb="tab-highlight"] {background:#B84C58;}
[data-testid="stCaptionContainer"] {color:#64748B;}
[data-testid="stMultiSelect"] [data-baseweb="select"] > div {background:#F7F9FC;border-color:#DCE4EC;border-radius:8px;}
[data-testid="stTextInput"] input {background:white;color:#203449;}
.stButton button, .stDownloadButton button {border:1px solid #D8E2E9;border-radius:8px;background:white;color:#203449;font-weight:600;}
.stButton button:hover,.stDownloadButton button:hover {border-color:#287D83;color:#287D83;}
.nf-header {display:flex;align-items:center;justify-content:space-between;gap:18px;background:#fff;border:1px solid #E1E7EE;border-radius:14px;padding:20px 25px;margin:0 0 7px;}
.nf-brand {display:flex;align-items:center;gap:17px;}
.nf-name {font-size:29px;font-weight:850;letter-spacing:2.4px;line-height:1.12;color:#203449;}
.nf-sub {font-size:12px;letter-spacing:1.4px;font-weight:650;color:#64748B;margin-top:6px;}
.nf-date {text-align:right;color:#64748B;font-size:12px;line-height:1.55;}
.nf-date b {color:#203449;font-size:13px;}
.nf-kpi {border:1px solid #E1E7EE;border-radius:12px;background:#fff;padding:17px 18px 15px;min-height:120px;}
.nf-kpi-label {font-size:13px;color:#526477;font-weight:600;}
.nf-kpi-num {font-size:clamp(25px,2.8vw,36px);font-weight:750;letter-spacing:-1.2px;line-height:1.3;color:#203449;margin:5px 0;}
.nf-kpi-note {font-size:12px;color:#64748B;}
.nf-heading {font-size:20px;font-weight:750;color:#203449;letter-spacing:-.35px;margin:10px 0 3px;}
.nf-section {font-size:15px;font-weight:750;color:#203449;margin:1px 0 4px;}
.nf-desc {font-size:12px;color:#64748B;line-height:1.5;margin-bottom:6px;}
.nf-insight {background:white;border:1px solid #E1E7EE;border-left:4px solid #287D83;border-radius:9px;padding:13px 17px;line-height:1.6;color:#203449;font-size:14px;}
.nf-insight b {color:#17545E;}
.nf-side {font-size:11px;letter-spacing:1.5px;color:#64748B;font-weight:750;margin-bottom:8px;}
@media(max-width:800px){.block-container{padding:1rem}.nf-header{padding:14px;flex-wrap:wrap}.nf-date{text-align:left}.nf-kpi{min-height:100px;padding:12px}}
</style>''', unsafe_allow_html=True)

@st.cache_data
def get_data(): return load_data()
df,countries,genres=get_data()
keys=['types','years','country_names','genre_names','ratings','lookup']
def reset():
    for k in keys: st.session_state.pop(k,None)

def fmt(n): return f'{n:,.0f}'.replace(',','.')
def pct(n): return f'{n:.2f}'.replace('.',',')+'%'
def html(s): st.markdown(s,unsafe_allow_html=True)
def heading(title,desc=''):
    html(f'<div class="nf-heading">{escape(title)}</div><div class="nf-desc">{escape(desc)}</div>')
def panel(title,desc=''):
    html(f'<div class="nf-section">{escape(title)}</div><div class="nf-desc">{escape(desc)}</div>')
def insight(text): html('<div class="nf-insight"><b>Insight</b> · '+escape(text)+'</div>')
def card(label,value,note):
    html(f'<div class="nf-kpi"><div class="nf-kpi-label">{escape(label)}</div><div class="nf-kpi-num">{escape(str(value))}</div><div class="nf-kpi-note">{escape(note)}</div></div>')

with st.sidebar:
    html('<div class="nf-side">CONTENT INTELLIGENCE / 06</div>')
    st.header('Bộ lọc dữ liệu')
    st.caption('Không chọn = tất cả. Các giá trị trong một nhóm lọc kết hợp OR; giữa các nhóm là AND.')
    st.button('Đặt lại toàn bộ',on_click=reset,width='stretch')
    types=st.multiselect('Loại hình',['Movie','TV Show'],key='types',placeholder='Tất cả loại hình')
    years=st.multiselect('Năm bổ sung',sorted(df.added_year.dropna().astype(int).unique().tolist()),key='years',placeholder='Tất cả năm')
    country_names=st.multiselect('Quốc gia sản xuất',sorted(countries.country.unique()),key='country_names',placeholder='Tất cả quốc gia')
    genre_names=st.multiselect('Thể loại',sorted(genres.genre.unique()),key='genre_names',placeholder='Tất cả thể loại')
    ratings=st.multiselect('Phân loại độ tuổi',sorted(df.rating.unique()),key='ratings',placeholder='Tất cả phân loại')
    st.divider()
    st.caption('Nguồn: Netflix Movies and TV Shows (Kaggle). Dữ liệu lịch sử, không phải danh mục Netflix hiện tại.')
view=filter_titles(df,countries,genres,types,years,country_names,genre_names,ratings)
c=countries[countries.show_id.isin(view.show_id)]
g=genres[genres.show_id.isin(view.show_id)]
n,m,t,k=metrics(view,countries)

def draw(fig,height=320):
    horizontal=any(getattr(tr,'orientation',None)=='h' for tr in fig.data)
    kinds={tr.type for tr in fig.data}
    legend=(len(fig.data)>1 or 'pie' in kinds) and fig.layout.showlegend is not False
    fig.update_layout(template='plotly_white',paper_bgcolor='#FFFFFF',plot_bgcolor='#FFFFFF',height=height,
        font=dict(family='Arial, sans-serif',color=NAVY,size=12),margin=dict(l=12,r=26,t=48 if legend else 12,b=42),
        legend=dict(orientation='h',y=1.04,x=0,bgcolor='#FFFFFF',font=dict(color=NAVY,size=12)),legend_title_text='',
        showlegend=legend,hoverlabel=dict(bgcolor=NAVY,font_color='white'),colorway=[BLUE,TEAL,RED],bargap=.28)
    fig.update_xaxes(gridcolor=GRID,showgrid=horizontal,zeroline=False,automargin=True,tickfont=dict(color=MUTED),title_font=dict(color=NAVY))
    fig.update_yaxes(gridcolor=GRID,showgrid=not horizontal,zeroline=False,automargin=True,tickfont=dict(color=MUTED),title_font=dict(color=NAVY))
    if 'heatmap' in kinds:
        fig.update_xaxes(showgrid=False);fig.update_yaxes(showgrid=False)
    st.plotly_chart(fig,width='stretch',theme=None,config=CONFIG)

def top_bar(data,col):
    top=data.groupby(col).show_id.nunique().nlargest(8).sort_values().rename('titles').reset_index()
    if top.empty: st.info('Không có nhóm đã xác định.');return
    fig=px.bar(top,x='titles',y=col,orientation='h',text='titles',color_discrete_sequence=[BLUE],labels={'titles':'Số nội dung',col:''})
    fig.update_traces(text=top.titles.map(fmt),textposition='outside',cliponaxis=False,marker_line_width=0)
    fig.update_xaxes(range=[0,top.titles.max()*1.25]);draw(fig,335)

html('''<div class="nf-header"><div class="nf-brand"><svg width="34" height="46" viewBox="0 0 32 42" aria-label="Netflix N"><path fill="#B20710" d="M4 1h8v40l-8 1zM20 1h8v41l-8-1z"/><path fill="#E50914" d="M4 1h8l16 41-8-1z"/></svg><div><div class="nf-name">NETFLIX</div><div class="nf-sub">CONTENT INTELLIGENCE · NHÓM 06</div></div></div><div class="nf-date"><b>Phân tích chiến lược nội dung</b><br>Danh mục lịch sử · đến 25/09/2021</div></div>''')
st.caption(f'Phạm vi đang xem: {fmt(n)} / {fmt(len(df))} nội dung · Bộ lọc áp dụng đồng thời cho hai Tab')
tab1,tab2=st.tabs(['01   Tổng quan & KPI','02   Phân tích chuyên sâu & Tra cứu'])
with tab1:
    heading('Bức tranh danh mục','Quy mô, cơ cấu loại hình và nguồn nội dung theo phạm vi lọc.')
    for col,label,value,note in zip(st.columns(4),['Tổng nội dung','Movie','TV Show','Quốc gia đã biết'],[n,m,t,k],['Mã nội dung duy nhất',pct(m/n*100)+' danh mục' if n else 'Không có dữ liệu',pct(t/n*100)+' danh mục' if n else 'Không có dữ liệu','Không tính Unknown']):
        with col: card(label,fmt(value),note)
    if not n: st.info('Không có nội dung phù hợp. Hãy thay đổi hoặc đặt lại bộ lọc.')
    else:
        left,right=st.columns([2,1],gap='medium')
        with left:
            with st.container(border=True):
                panel('Nội dung bổ sung theo năm','Đếm show_id theo năm bổ sung và loại hình.')
                a=view.dropna(subset=['added_year']).groupby(['added_year','type']).show_id.nunique().rename('titles').reset_index()
                if len(a):
                    a['Năm']=a.added_year.astype(str).replace({'2021':'2021*'})
                    fig=px.bar(a,x='Năm',y='titles',color='type',color_discrete_map=COLORS,barmode='stack',labels={'titles':'Số nội dung','type':''})
                    fig.update_traces(marker_line_width=0);draw(fig,335)
                else: st.info('Không có ngày bổ sung đã biết.')
                st.caption('* 2021 đến 25/09; không tính bản ghi thiếu ngày bổ sung.')
        with right:
            with st.container(border=True):
                panel('Cơ cấu nội dung','Tỷ trọng trong danh mục đang xem.')
                b=view.groupby('type').show_id.nunique().rename('titles').reset_index()
                fig=px.pie(b,names='type',values='titles',color='type',color_discrete_map=COLORS,hole=.72)
                fig.update_traces(textinfo='percent',textfont=dict(color='white',size=13),marker=dict(line=dict(color='white',width=2)),sort=False)
                fig.add_annotation(x=.5,y=.5,text=f'<b>{fmt(n)}</b><br><span style="font-size:11px">Nội dung</span>',showarrow=False,font=dict(size=22,color=NAVY))
                draw(fig,335)
                st.caption(f'Movie: {pct(m/n*100)} · TV Show: {pct(t/n*100)}')
        insight(f'{"Movie" if m>=t else "TV Show"} chiếm tỷ trọng lớn nhất ({pct(max(m,t)/n*100)}). Có {fmt(k)} quốc gia sản xuất đã xác định. Xem Tab 02 để phân tích sâu cơ cấu và chất lượng dữ liệu.')
        heading('Nguồn và thể loại','Xếp hạng theo số nội dung duy nhất, không cộng các nhóm để suy ra tổng.')
        l,r=st.columns(2,gap='medium')
        with l:
            with st.container(border=True):
                panel('Top quốc gia sản xuất','8 quốc gia có nhiều nội dung nhất; loại Unknown.')
                top_bar(c[c.country.ne('Unknown')],'country')
        with r:
            with st.container(border=True):
                panel('Top thể loại','8 nhãn thể loại phổ biến nhất trong phạm vi lọc.')
                top_bar(g,'genre')
        st.caption('Một nội dung có thể thuộc nhiều quốc gia và nhiều thể loại.')
with tab2:
    heading('Chẩn đoán thay đổi cơ cấu','Đối chiếu cùng kỳ 01/01–25/09/2020 và 2021 trên danh mục lịch sử.')
    if view.empty: st.info('Không có dữ liệu phù hợp với bộ lọc.')
    else:
        ytd,delta,quality=period_analysis(view,countries)
        if (quality.total>0).all():
            yy=ytd.pivot(index='added_year',columns='type',values='titles')
            m0,m1=int(yy.loc[2020,'Movie']),int(yy.loc[2021,'Movie']);t0,t1=int(yy.loc[2020,'TV Show']),int(yy.loc[2021,'TV Show'])
            change=lambda a,b: f'{(b/a-1)*100:+.2f}%'.replace('.',',') if a else 'N/A'
            for col,label,val,note in zip(st.columns(4),['Tăng trưởng Movie','Tăng trưởng TV Show','Thay đổi TV Show','Thiếu quốc gia 2021'],[change(m0,m1),change(t0,t1),f'{t1-t0:+d}',pct(quality.loc[2021,'pct'])],[f'{fmt(m0)} → {fmt(m1)}',f'{fmt(t0)} → {fmt(t1)}','Số nội dung tăng/giảm',f'2020: {pct(quality.loc[2020,"pct"])}']):
                with col: card(label,val,note)
            l,r=st.columns(2,gap='medium')
            with l:
                with st.container(border=True):
                    panel('So sánh cùng kỳ 2020–2021','So sánh số nội dung trên cùng khoảng thời gian.')
                    ytd['Năm']=ytd.added_year.astype(str)
                    fig=px.bar(ytd,x='Năm',y='titles',color='type',color_discrete_map=COLORS,barmode='group',text='titles',labels={'titles':'Số nội dung','type':''})
                    fig.update_traces(textposition='outside',cliponaxis=False);fig.update_yaxes(range=[0,max(1,ytd.titles.max())*1.18]);draw(fig,315)
            with r:
                with st.container(border=True):
                    panel('Phân rã thay đổi số TV Show','Ba nhóm nguồn sản xuất loại trừ nhau.')
                    fig=go.Figure(go.Bar(x=delta.delta,y=delta.index,orientation='h',marker_color=[TEAL if x>=0 else RED for x in delta.delta],text=[f'{v:+d}' for v in delta.delta],textposition='outside',cliponaxis=False))
                    lim=max(1,abs(delta.delta).max())*1.30
                    fig.update_xaxes(range=[min(0,delta.delta.min())-lim*.20,max(0,delta.delta.max())+lim*.25],title='2021 − 2020');fig.add_vline(x=0,line_color=MUTED);fig.update_yaxes(autorange='reversed');draw(fig,315)
            insight(f'Thay đổi ròng {t1-t0:+d} TV Show; nhóm chưa biết quốc gia {int(delta.loc["Chưa biết","delta"]):+d}. Tỷ lệ thiếu quốc gia: {pct(quality.loc[2020,"pct"])} → {pct(quality.loc[2021,"pct"])}. Phân rã mô tả, không phải quan hệ nhân quả.')
        else: st.info('Cần dữ liệu ở cả hai kỳ để so sánh. Hãy bỏ bộ lọc năm hoặc chọn cả 2020 và 2021.')
        heading('Phân tích đa biến','Đọc cơ cấu loại hình và thể loại trong từng quốc gia sản xuất.')
        cd=c[c.country.ne('Unknown')].merge(view[['show_id','type']],on='show_id')
        ct=cd.groupby(['country','type']).show_id.nunique().unstack(fill_value=0).reindex(columns=['Movie','TV Show'],fill_value=0)
        ct['total']=ct.sum(axis=1);ct=ct.nlargest(8,'total')
        if len(ct):
            with st.container(border=True):
                panel('Cơ cấu loại hình theo quốc gia','8 quốc gia đứng đầu theo số nội dung; mỗi thanh cộng thành 100%.')
                shares=ct[['Movie','TV Show']].div(ct.total,axis=0).mul(100).reset_index().melt(id_vars='country',var_name='type',value_name='share')
                fig=px.bar(shares,x='share',y='country',color='type',orientation='h',color_discrete_map=COLORS,barmode='stack',labels={'share':'Tỷ trọng (%)','country':'','type':''})
                fig.update_xaxes(range=[0,100],ticksuffix='%');fig.update_yaxes(categoryorder='array',categoryarray=ct.index.tolist(),autorange='reversed');draw(fig,340)
            with st.container(border=True):
                panel('Quốc gia × thể loại','Tỷ lệ nội dung mang từng nhãn thể loại trong mỗi quốc gia.')
                top_c=ct.index[:6].tolist();top_g=g.groupby('genre').show_id.nunique().nlargest(8).index.tolist()
                cg=c[c.country.isin(top_c)].merge(g[g.genre.isin(top_g)],on='show_id')
                counts=cg.groupby(['country','genre']).show_id.nunique().unstack(fill_value=0).reindex(index=top_c,columns=top_g,fill_value=0)
                h=counts.div(ct.loc[top_c,'total'],axis=0)*100
                import textwrap
                ticks=['<br>'.join(textwrap.wrap(str(x),width=15)) for x in h.columns]
                fig=go.Figure(go.Heatmap(z=h.to_numpy(),x=h.columns.tolist(),y=h.index.tolist(),colorscale=[[0,'#F0F7F7'],[.5,'#7AB9BA'],[1,'#17545E']],zmin=0,zmax=100,xgap=2,ygap=2,colorbar=dict(ticksuffix='%',thickness=13),hovertemplate='%{y}<br>%{x}<br>%{z:.1f}%<extra></extra>'))
                for i, country in enumerate(h.index):
                    for j, genre in enumerate(h.columns):
                        v=h.iloc[i,j];fig.add_annotation(x=genre,y=country,text=f'{v:.1f}%',showarrow=False,font=dict(size=10,color='white' if v>=65 else NAVY))
                fig.update_xaxes(tickmode='array',tickvals=h.columns.tolist(),ticktext=ticks,tickangle=0);fig.update_yaxes(autorange='reversed');draw(fig,400)
                st.caption('Mẫu số: số nội dung của từng quốc gia. Một tiêu đề có nhiều nhãn nên tổng các tỷ lệ có thể vượt 100%.')
        else: st.info('Không có quốc gia đã xác định trong phạm vi lọc.')
    heading('Tra cứu danh mục','Tìm nhanh theo tên hoặc mã nội dung và tải đúng tập kết quả đang xem.')
    with st.container(border=True):
        term=st.text_input('Tên phim hoặc mã show_id',key='lookup',placeholder='Ví dụ: s1 hoặc Stranger Things').strip()
        results=view if not term else view[view.title.str.contains(term,case=False,regex=False,na=False)|view.show_id.str.contains(term,case=False,regex=False,na=False)]
        cols=['show_id','title','type','country','rating','release_year','date_added','duration','listed_in']
        st.caption(f'{fmt(len(results))} kết quả · Tìm kiếm chỉ áp dụng cho bảng tra cứu.')
        st.dataframe(results[cols],hide_index=True,width='stretch',height=360)
        st.download_button('Tải CSV kết quả tra cứu',results[cols].to_csv(index=False).encode('utf-8-sig'),file_name='netflix_filtered.csv',mime='text/csv')
st.divider()
st.caption('Nhóm 06 · Thực hành Trực quan hóa dữ liệu | Không có lượt xem, doanh thu hay chi phí; không suy ra hiệu quả kinh doanh hoặc chiến lược hiện tại. Logo N minh họa cho đồ án học tập, không đại diện cho Netflix.')
