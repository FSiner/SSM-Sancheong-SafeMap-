from pathlib import Path
import json, unicodedata as ud
import pandas as pd
import networkx as nx
import streamlit as st

D=Path(__file__).resolve().parent/'data'
N=['roads.geojson','districts.geojson','population.geojson','shelters.geojson','graph_nodes.csv','graph_edges.csv','읍면별_고립인구_v2.csv','후보지_TOP10_v2.csv']
S=['완화','중간','강한']; T=[.7,.5,.3]
R=[(156,3943.7,2909.3),(5408,31841.4,26991.3),(392,9062.2,6874.7),(5644,31930.7,27080.6),(800,19457.5,15165),(6052,31938,27087.9)]
C=[9062.2,8304.1,7887.1,7479.2,7095.6,6797.7,6547,6301.2,6101.6,5910.1,5729.4]

def norm(x):return ud.normalize('NFC',str(x))
def ident(x):return str(x).strip().removesuffix('.0')
def files(d):return {norm(p.name):p for p in d.iterdir() if p.is_file()} if d.is_dir() else {}
@st.cache_data(show_spinner=False)
def load(p,stamp):
    if p.suffix=='.geojson':return json.loads(p.read_text(encoding='utf-8-sig'))
    return pd.read_csv(p,dtype=str,encoding='utf-8-sig').rename(columns=norm)
def get(i):
    p=F.get(N[i])
    if not p:st.warning('data/ 폴더에 필요: '+N[i]);st.stop()
    return load(p,p.stat().st_mtime_ns)
def state(p,t):
    if (p.get('valid_pixels') or 0)<20 or p.get('hi') is None:return 2
    return int(float(p['hi'])>=t)
def sim(nodes,edges,pop,sh,cut):
    g=nx.MultiGraph();g.add_nodes_from(nodes.node_id.map(ident))
    for a,b,k in edges[['u','v','link_id']].itertuples(index=False,name=None):
        if ident(k) not in cut:g.add_edge(ident(a),ident(b),key=ident(k))
    s={ident(f['properties']['node_id']) for f in sh['features']}
    a=pd.DataFrame([f['properties'] for f in pop['features']]);p=pd.to_numeric(a.p);v=a.node_id.map(ident)
    if not s or not s<=set(g) or not set(v)<=set(g) or p.isna().any() or (p<0).any() or abs(p.sum()-32480)>1:raise ValueError('연결 노드 또는 보정 인구 합계 확인 필요')
    ok=set()
    for c in nx.connected_components(g):
        if c&s:ok.update(c)
    return p[~v.isin(ok)].sum()

def cards(*pairs):
    for col,(k,v) in zip(st.columns(len(pairs)),pairs):
        with col.container(border=True):st.metric(k,v)
def table(df):st.dataframe(df,hide_index=True,use_container_width=True)
def pick():
    a,b=st.columns(2)
    i=a.radio('도로 주변 고위험 구역 비율이 얼마 이상이면 막을까요?',range(3),index=st.session_state.get('intensity',1),format_func=lambda x:f'{S[x]} {T[x]:.0%}',horizontal=True)
    j=b.radio('위험 정보가 부족한 도로는 어떻게 할까요?',range(2),index=st.session_state.get('unknown',0),format_func=lambda x:['통행 유지 · 하한','모두 차단 · 상한'][x],horizontal=True)
    st.session_state.update(intensity=i,unknown=j)
    st.caption('기준을 낮추면 더 많은 도로가 막힙니다. 정보가 부족한 도로를 열어 두어도 안전하다는 뜻은 아닙니다.')
    return i,j

def go(p):st.session_state.nav=p
def nextpage(label,p):st.button(label+'  →',on_click=go,args=(p,),type='primary',key='next'+p)
POP=dict(zip('산청읍 차황면 오부면 생초면 금서면 삼장면 시천면 생비량면 신등면 단성면 신안면'.split(),[6434,1245,949,1791,2984,1604,3779,1154,1807,5405,5328]))
def title(t,note=''):
    a,b=st.columns([.91,.09],vertical_alignment='center');a.subheader(t)
    with b.popover('ⓘ',help='분석 기준 및 한계 안내'):
        st.markdown('**분석 기준 및 한계 안내**')
        if note:st.write(note)
        st.write('미도달 인구는 민방위 시설까지 도로가 이어지지 않는 보정 인구입니다. 실제 고립자 수가 아닙니다.')
        st.write('도로 주변 50m에서 유효 픽셀 20개 미만은 위험 미상입니다. 미차단·전부 차단은 두 가지 가정입니다.')
        st.caption('산불·강수량·이동시간·수용 한도 미반영. 시설의 산사태 대피 적합성 미검증.')
def lobby():
    st.markdown('<div class="hero"><b>경상남도　 /　 산청군　　도로망 분석</b><h1>도로가 끊겨도<br>대피시설까지 갈 수 있을까?</h1>산청군 11개 읍면의 도로와 민방위 시설을 연결했습니다.<br>지도에서 직접 길을 막아 보고, 시설까지 갈 수 없는 주민 수를 확인하세요.</div>',unsafe_allow_html=True)
    left,right=st.columns([2,1]);left.button('지도에서 분석 시작  →',key='start',type='primary',on_click=go,args=(P[2],),use_container_width=True);right.button('자료 및 분석 기준',on_click=go,args=(P[5],),use_container_width=True)
    title('분석 요약  ·  중간 차단','고위험 비율 50% 이상 차단, 위험 미상 도로 통행 유지. 지도에서 직접 고른 조건과 별개입니다.')
    st.caption('위험 미상 도로는 차단하지 않은 경우 · 시설을 추가하면 얼마나 달라질까요?')
    cards(('차단 도로','392개'),('미도달 인구','9,062.2명'),('후보 10곳 추가 후','5,729.4명'),('미도달 감소','36.8%'))
    st.write('위험 정보가 부족한 도로는 **5,252개(71.2%)**입니다. 이 도로까지 모두 차단하면 미도달 인구는 31,930.7명입니다.')
    st.divider();st.markdown('### 다른 분석 보기')
    for k,t in [(1,'고위험 구역의 비율에 따라 차단 결과가 어떻게 달라지는지 비교합니다.'),(3,'시나리오별 미도달 인구를 읍면 단위로 확인합니다.'),(4,'시설을 하나씩 추가했을 때 다시 연결되는 인구를 확인합니다.')]:
        a,b=st.columns([1,2.6]);a.button(P[k]+'　↗',on_click=go,args=(P[k],),use_container_width=True);b.write(t)
    st.caption('미도달 인구는 도로망에서 기존 시설까지 길이 이어지지 않는 주민의 추정치입니다. 실제 고립 신고 인원이 아닙니다.')

def overview():
    i,j=pick();n,p,q=R[2*i+j]
    title('시나리오 결과','고위험 구역 비율은 산사태 발생확률이 아닙니다.')
    st.markdown(f'''<div class="hero"><div>대피시설 미도달 추정 인구　/　{S[i]} 차단 · {['하한','상한'][j]}</div><strong>{p:,.1f}명</strong>　전체의 {p/32480:.2%}<br>도로 주변 1~2등급 비율이 {T[i]:.0%} 이상인 링크 차단 · 위험 미상 링크 {['유지','전부 차단'][j]}</div>''',unsafe_allow_html=True)
    cards(('차단 링크',f'{n:,} / 7,372'),('위험 미상 링크','5,252개 · 71.2%'),('원거리 격자 제외 시',f'{q:,.1f}명'))
    st.caption('최근접 도로 노드가 500m보다 먼 격자를 제외하면 분석 대상도 약 4,850명 줄어듭니다.')
    st.subheader('위험 미상 도로를 어떻게 처리하느냐에 따른 차이')
    table(pd.DataFrame([[S[k],f'{T[k]:.0%}',f'{R[2*k][1]:,.1f}명',f'{R[2*k+1][1]:,.1f}명'] for k in range(3)],columns=['강도','고위험 비율 기준','미차단 · 하한','전부 차단 · 상한']))
    st.caption('출처: Colab PART B v2 실행 결과 고정값. 두 극단 가정이며 실제 피해의 예측 범위가 아닙니다.')

def build(r,d,p,h,v,e):
    from shapely.geometry import shape
    from shapely.ops import transform,unary_union
    from shapely import make_valid
    from pyproj import Transformer
    tr=Transformer.from_crs(4326,5179,always_xy=True).transform
    def geom(f):return transform(tr,shape(f['geometry']))
    def parts(g):
        if g.is_empty:return
        if hasattr(g,'geoms'):
            for a in g.geoms:yield from parts(a)
        else:yield g
    def coords(r):return [[round(x,2),round(y,2)] for x,y,*_ in r.coords]
    def rings(g):return [coords(l) for a in parts(g) if a.geom_type=='Polygon' for l in [a.exterior,*a.interiors]]
    def point(g):return list(g.representative_point().coords[0])[:2]
    gs=[make_valid(geom(f)) for f in d['features']];b=unary_union(gs)
    if not b.is_valid or b.is_empty:raise ValueError('산청군 경계 확인 필요')
    areas=[[f['properties']['ADM_NM'],point(g),rings(g.simplify(4))] for f,g in zip(d['features'],gs)]
    risk={};lines=[]
    for f in r['features']:
        a=f['properties'];k=ident(a['LINK_ID']);risk[k]=None if state(a,.5)==2 else float(a['hi'])
        g=geom(f)
        for q in parts(g if b.covers(g) else g.intersection(b)):
            if q.geom_type=='LineString':lines.append([k,coords(q),list(q.bounds)])
    edges=[[ident(a),ident(b_),ident(k)] for a,b_,k in e[['u','v','link_id']].itertuples(index=False,name=None)]
    ids={a[2] for a in edges};nodes=set(v.node_id.map(ident));sh=[[ident(f['properties']['node_id']),*point(geom(f))] for f in h['features']];pop=[[ident(f['properties']['node_id']),float(f['properties']['p']),*point(geom(f))] for f in p['features']]
    for a,f in zip(sh,h['features']):a.extend(f['geometry']['coordinates'][:2])
    if len(ids)!=len(edges) or ids!=risk.keys() or not lines:raise ValueError('도로 ID 중복 또는 지도와 도로망 불일치')
    if not sh or not {n for a in edges for n in a[:2]}<=nodes or not {a[0] for a in sh+pop}<=nodes or abs(sum(a[1] for a in pop)-32480)>1:raise ValueError('노드 연결 또는 보정 인구 합계 확인 필요')
    return dict(nodes=list(nodes),edges=edges,r=risk,p=pop,s=sh,lines=lines,outline=rings(b),center=point(b),box=b.bounds,areas=areas)
@st.cache_data(show_spinner='산청군 도로망을 준비하고 있습니다.')
def payload(paths):
    data=build(*(load(Path(p),t) for p,t in paths))
    return json.dumps(data,separators=(',',':'),allow_nan=False).replace('<',r'\u003c')
def sites(a,v,d):
    from shapely.geometry import Point,shape
    from shapely.ops import unary_union
    from pyproj import Transformer
    tr=Transformer.from_crs(5179,4326,always_xy=True).transform
    g=unary_union([shape(f['geometry']).buffer(0) for f in d['features']]);out=[]
    xy={ident(n):(float(x),float(y)) for n,x,y in v[['node_id','x','y']].itertuples(index=False,name=None)}
    for i,(_,r) in enumerate(a.sort_values('해소인구',key=pd.to_numeric,ascending=False).iterrows(),1):
        k=ident(r['후보노드'])
        if k not in xy:continue
        x,y=xy[k];lon,lat=tr(x,y)
        if not g.covers(Point(lon,lat)):continue
        out.append(dict(rank=i,x=x,y=y,name=norm(r['읍면']),people=float(r['해소인구']),dist=float(r['기존시설최소거리_m']),known=int(float(r['위험정보확보도로수'])),roads=int(float(r['연결도로수'])),lat=lat,lon=lon))
    return out

def mapping():
    import streamlit.components.v1 as ui
    paths=[]
    for i in range(6):
        if N[i] not in F:st.warning('data/ 폴더에 필요: '+N[i]);return
        p=F[N[i]];paths.append((str(p),p.stat().st_mtime_ns))
    data=json.loads(payload(paths));data['fac']=json.loads((D.parent/'facilities.json').read_text(encoding='utf8'))
    st.markdown('<style>iframe[title="streamlit.components.v1.html"],iframe[data-testid="stIFrame"]{height:clamp(540px,calc(100dvh - 135px),940px)!important;width:100%}.block-container{padding-top:3.6rem}</style>',unsafe_allow_html=True)
    data['sites']=[]
    if N[7] in F:
        try:
            a=get(7);data['sites']=sites(a,get(4),get(1))
            if len(data['sites'])<len(a):st.caption(f"후보 {len(a)}곳 중 군 경계 안에서 좌표를 확인한 {len(data['sites'])}곳만 표시합니다.")
        except (ValueError,KeyError,TypeError):st.warning('후보지 좌표 연결 실패 · graph_nodes.csv의 x, y 및 후보노드 열 확인 필요')
    ui.html((D.parent/'map.html').read_text(encoding='utf-8').replace('__DATA__',json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')),height=710,scrolling=True)
    st.caption('산청군 경계 안의 도로만 표시합니다. 우회 경로를 유지하기 위해 계산과 일괄 차단에는 군 경계 밖 분석 링크도 포함합니다. 지도 선택은 화면 이동 시 초기화됩니다.')
    st.caption('읍면별 표는 직접 선택한 도로가 아닌 사전 계산된 시나리오 결과입니다.')

def district():
    a=get(6);i,j=pick();cols=[c for c in a if S[i] in c and ['하한','상한'][j] in c]
    if len(cols)!=1:st.warning('시나리오 열 이름 확인 필요');table(a);return
    b=a[['읍면',cols[0]]].copy();b.columns=['읍면','미도달 인구(명)'];b=b.astype({'미도달 인구(명)':float}).sort_values('미도달 인구(명)',ascending=False)
    if abs(b.iloc[:,1].sum()-R[2*i+j][1])>6:st.warning('읍면 합계와 v2 요약 불일치')
    title('읍면별 고립 취약성 순위','미도달률 = 읍면 미도달 인구 ÷ 해당 읍면 보정 인구. 읍면별 인구를 반올림한 결과로 순위를 계산합니다.')
    b['읍면 인구']=b.읍면.map(norm).map(POP)
    if b['읍면 인구'].isna().any():st.warning('읍면명 확인 필요');table(b);return
    b['미도달률(%)']=100*b.iloc[:,1]/b['읍면 인구']
    key=st.radio('순위 기준',['미도달률(%)','미도달 인구(명)'],horizontal=True)
    b.insert(0,'순위',b[key].rank(method='min',ascending=False).astype(int));b=b.sort_values(['순위','읍면'])
    st.caption('높을수록 대피시설까지 길이 끊긴 주민 비율 또는 인원이 큽니다. 산사태 발생확률 순위가 아닙니다.')
    st.dataframe(b,hide_index=True,use_container_width=True,height=460,column_config={'미도달률(%)':st.column_config.ProgressColumn('미도달률',min_value=0,max_value=100,format='%.2f%%')})
    with st.expander('전체 조건 보기'):table(a)

def candidate():
    title('시설 추가 전후','순위대로 가상 시설을 추가한 결과입니다. 후보지는 최적 입지가 아닌 1차 선별 지점입니다.')
    nextpage('지도에서 후보지 위치 확인',P[2])
    a=get(7);st.caption('중간 차단 · 위험 미상 미차단 기준 / Colab v2 누적 효과')
    if a.empty:st.info('선별된 후보지 없음');return
    if len(a)==10 and all(abs(float(y)-(C[k]-C[k+1]))<.21 for k,y in enumerate(a.해소인구)):
        n=st.slider('순위에 따라 추가할 시설 수',0,10,3);p=C[0]-C[n]
        cards(('추가 전','9,062.2명'),('추가 후 미도달',f'{C[n]:,.1f}명'),('감소 추정',f'{p:,.1f}명 · {p/C[0]:.1%}'))
        a.insert(0,'선택',['포함' if k<n else '—' for k in range(10)])
    else:st.warning('후보지 표와 v2 누적 효과 자료가 달라 효과 표시 생략')
    a.insert(0,'순위',range(1,len(a)+1))
    fields={'읍면':'읍면','해소인구':'다시 연결되는 인구(명)','인구가중평균직선거리_m':'주민 평균 직선거리(m)','기존시설최소거리_m':'가장 가까운 기존 시설(m)','연결도로수':'연결 도로(개)','위험정보확보도로수':'위험정보 확보 도로(개)'}
    if len(a)>1 and set(fields)<=set(a):
        st.divider();title('후보지 두 곳 비교','주민 평균은 인구 가중 직선거리입니다. 도로 이동 거리나 시간이 아닙니다.')
        fmt=lambda i:f'{i+1}위 · {a.at[i,"읍면"]} / 구역 {a.at[i,"구역"] if "구역" in a else i+1}'
        l,r=st.columns(2);x=l.selectbox('후보 A',range(len(a)),format_func=fmt);y=r.selectbox('후보 B',[i for i in range(len(a)) if i!=x],format_func=fmt)
        f=a.loc[[x,y],list(fields)].rename(columns=fields).T;f.columns=[fmt(x),fmt(y)];table(f.rename_axis('비교 항목').reset_index())
        d=float(a.at[x,'해소인구'])-float(a.at[y,'해소인구']);st.write(f'두 후보지의 해소 인구 차이 **{abs(d):,.1f}명**')
        if any(float(a.at[i,'위험정보확보도로수'])==0 for i in (x,y)):st.warning('연결 도로의 위험정보가 없는 후보지가 포함됐습니다. 현장 확인이 필요합니다.')
    st.subheader('전체 후보지');table(a);st.caption('1차 선별 결과입니다. 위험정보 확보 도로가 0개여도 안전하다는 뜻이 아닙니다. 부지 안전성과 수용 한도는 미검증입니다.')

def info():
    st.markdown('### 사용 기술')
    st.markdown('**웹앱**　Python · Streamlit · JavaScript · HTML Canvas · CSS  \n**데이터·공간 분석**　Pandas · NumPy · GeoPandas · Rasterio · Shapely · PyProj  \n**도로망 분석**　NetworkX · MultiGraph  \n**기계학습**　Scikit-learn · K-means 군집화  \n**모의실험**　Monte Carlo')
    st.caption('K-means와 Monte Carlo는 Colab 기존 분석에서 사용. 지도에서 실시간 예측을 수행하지 않습니다.')
    st.caption('시설 정보: 민방위대피시설_경상남도.csv · 산청군 사용중 13곳. 위치가 일치하는 시설만 상세 정보 표시.')
    st.divider()
    st.write(f'**{len(set(N)&set(F))} / 8** 파일 발견 · 파일명 기준')
    table(pd.DataFrame({'파일':N,'상태':['있음' if x in F else '누락' for x in N]}))
    st.markdown('''**분석 기준**  
도로 양쪽 50m 내 유효 픽셀 20개 이상일 때 1~2등급 비율 사용. 20개 미만은 위험 미상. 기준은 분석용 가정입니다.

**해석 범위**  
보정 인구를 최근접 도로 노드에 연결하고 민방위 시설까지 경로 유무만 판정합니다. 산불·강수량·이동시간·시설 수용 한도와 실제 대피 적합성은 반영하지 않았습니다.

**자료 구분**  
요약과 누적 효과는 전달받은 v2 출력값입니다. 지도·직접 차단·읍면·후보지 표는 로컬 파일을 읽습니다.''')

def main():
    global F
    st.set_page_config(page_title='SSM · 산청군',layout='wide');F=files(D)
    st.markdown("""<style>.stApp,[data-testid=stHeader]{background:#f7f8f5;color:#1E2433}[data-testid=stSidebar],[data-testid=stVerticalBlockBorderWrapper]{background:#fff}.block-container{padding:3.8rem 3vw 1rem;max-width:1640px}h1,h2,h3{letter-spacing:-.045em}.hero{background:linear-gradient(115deg,#e1f3ec,#f0f6ee);border-left:5px solid #006b61;color:#1E2433;border-radius:18px;padding:clamp(20px,4vw,52px);line-height:1.8;word-break:keep-all}.hero h1{font-size:clamp(26px,3.4vw,48px);line-height:1.25;padding:18px 0}.hero strong{font-size:clamp(30px,4vw,50px)}.brand{font-weight:850;font-size:26px}.brand span{color:#006b61}[data-testid=stMetricValue]{font-size:clamp(21px,2vw,30px);font-weight:700}[data-testid=stSidebar] [role=radiogroup]{gap:14px}
[data-testid=stSidebar]{background:linear-gradient(165deg,#d2ede4 0%,#e6f2ee 58%,#cce5df 100%);border-right:1px solid #bdd7d0}
[data-testid=stSidebar] [role=radiogroup]{gap:5px}[data-testid=stSidebar] [role=radiogroup] label{border-radius:8px;padding:10px 12px;margin:0;width:100%;transition:background .15s}[data-testid=stSidebar] label:hover{background:#ffffff80}[data-testid=stSidebar] label:has(input:checked){background:#fff;box-shadow:inset 4px 0 #006b61}[data-testid=stSidebar] label:has(input:checked) p{font-weight:750;color:#00574d}.brand{letter-spacing:-1px}.brand:before{content:'S';color:white;background:#006b61;display:inline-block;padding:6px 8px;border-radius:9px;font-size:16px;vertical-align:middle;margin-right:10px}.area{border-top:1px solid #afd1c7;padding:16px 0;font-size:13px;color:#365850}.area b{font-size:17px;color:#103f37}.area div{display:flex;justify-content:space-between;align-items:center;padding-top:9px}.hero{background:radial-gradient(ellipse at 95% 130%,#9fd9c5 0 29%,transparent 29.2%),radial-gradient(ellipse at 88% 135%,#c0e5d8 0 42%,transparent 42.2%),linear-gradient(110deg,#e8f6f0,#d0ede3);border-radius:12px}.stApp{background:#f3f6f4}[data-testid=stVerticalBlockBorderWrapper]{border-color:#d2e3dd!important}[data-testid=stMetric]{border-top:3px solid #6eac9b;padding-top:9px}
[data-testid=stSidebar] [role=radiogroup] label>div:first-child:not([data-testid=stMarkdownContainer]){display:none!important}[data-testid=stSidebar] [role=radiogroup] label{min-height:42px;cursor:pointer;padding-left:18px}[data-testid=stSidebar] label:focus-within{outline:2px solid #217766}[data-testid=stSidebar] [role=radiogroup] label p{font-size:15px}[data-testid=stPopover] button{padding:0;min-width:32px;border:0;background:transparent;color:#006b61}[data-testid=stPopover] button p{font-size:19px}
</style>""",unsafe_allow_html=True)
    page=st.session_state.get('nav',P[0])
    if page not in P:page=P[0]
    if page==P[0]:
        st.markdown('<style>.block-container{max-width:1160px;padding-top:3rem}.hero{border-left:none;padding:36px 40px}.hero h1{font-size:clamp(30px,4vw,49px)}.mast{display:flex;align-items:center;justify-content:space-between;margin-bottom:10px;color:#21564d}.mast b{font-size:29px;letter-spacing:-1px}.mast span{font-size:13px}</style><div class="mast"><b>SSM　/　산청</b><span>대피 접근성 분석　·　11개 읍면</span></div>',unsafe_allow_html=True)
        lobby();st.caption('가상 차단 분석 · 실시간 대피 안내가 아닙니다.');return
    st.markdown('<style>[data-testid=stSidebar] button[kind]{justify-content:flex-start;border:0;padding:11px 16px;border-radius:8px}[data-testid=stSidebar] button[kind=secondary]{background:transparent;color:#204740}[data-testid=stSidebar] button[kind=secondary]:hover{background:#ffffffb0}</style>',unsafe_allow_html=True)
    with st.sidebar:
        st.markdown('<div class="brand">SS<span>M</span></div>',unsafe_allow_html=True);st.caption('산청군 대피 접근성 분석');st.divider();
        for i,item in enumerate(P):
            st.button(item,key='menu'+str(i),type='primary' if item==page else 'secondary',on_click=go,args=(item,),use_container_width=True)
        st.markdown('<section class="area"><b>경상남도 산청군</b><div>분석 지역 <b>11개 읍면</b></div><div>보정 인구 <b>32,480명</b></div><div>민방위 시설 <b>13곳</b></div></section>',unsafe_allow_html=True);st.caption(f'자료 파일　{len(set(N)&set(F))} / 8')
    k=P.index(page)
    if k==2:st.markdown("### 산청군　 /　도로 차단 지도")
    elif k:st.caption('산청군　/　11개 읍면　·　보정 인구 32,480명　·　민방위 시설 13곳');st.title(page)
    if k==3:st.caption('시나리오 기준 결과입니다. 지도에서 직접 고른 도로 목록은 반영하지 않습니다.')
    if k==4:st.info('후보지는 중간 차단 · 하한 한 가지 조건에서만 분석했습니다.')
    try:[lobby,overview,mapping,district,candidate,info][k]()
    except Exception as e:st.error(f'자료 또는 실행 환경 확인 필요: {e}')
    if 0<k<5:nextpage(['','지도에서 직접 막아보기','읍면별 시나리오 비교','시설 추가 효과 보기','자료와 한계 확인'][k],P[k+1])
    st.divider();st.caption('SSM　 /　가상 도로 차단 분석입니다. 실시간 대피 안내가 아닙니다.')
P=['시작 로비','차단 시나리오','도로 차단 지도','읍면별 취약성 순위','대피시설 후보지','자료 및 분석 기준']
if __name__=='__main__':main()
