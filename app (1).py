from pathlib import Path
import pandas as pd
import streamlit as st
from calculator import compare, best
P = Path(__file__).parent
st.set_page_config(page_title='알뜰배달단', page_icon='🛵', layout='centered')
st.markdown("""<style>
.stApp {background:#F2F7F5;color:#173C39}
.block-container {max-width:850px;padding-top:2rem;padding-bottom:3rem}
[data-testid="stHeader"] {background:transparent}
[data-testid="stVerticalBlockBorderWrapper"] {background:white;border:1px solid #DFE9E4;border-radius:20px;padding:12px;box-shadow:0 4px 18px #174D4508}
.hero {background:#174D45;border-radius:22px;padding:28px;color:white;margin:8px 0 18px}
.hero h2 {color:white!important;font-size:29px;line-height:1.4;margin:8px 0}
.hero p {color:#C9E6DE;margin:0;font-size:15px}
.eyebrow {font-size:11px;letter-spacing:2px;color:#A9D9C9;font-weight:700}
.brand {font-size:29px;font-weight:800;color:#173C39;line-height:1.3}
.brand-sub {font-size:11px;letter-spacing:2px;color:#258B78}
h1,h2,h3 {color:#173C39!important}
[data-testid="stMetric"] {background:#EFF7F3;border:1px solid #D8E9E3;padding:16px;border-radius:16px}
.stButton button {border-radius:12px;font-weight:700}
[data-testid="stProgress"] div[role="progressbar"] > div {background:#258B78}
</style>""",unsafe_allow_html=True)
a,b=st.columns([1,5],vertical_alignment='center'); a.image(str(P/'logo.png'),width=95)
b.markdown('<div class="brand">알뜰배달단</div><div class="brand-sub">SMART DELIVERY LAB · TEAM 04</div>',unsafe_allow_html=True)
st.markdown('<div class="hero"><div class="eyebrow">SMART ORDER, SMART SAVING</div><h2>먹고 싶은 건 그대로,<br>결제금액은 더 가볍게.</h2><p>배달비부터 할인 혜택까지, 가장 합리적인 주문을 찾아보세요.</p></div>',unsafe_allow_html=True)
menus=pd.read_csv(P/'menus.csv'); delivery=pd.read_csv(P/'restaurants.csv'); coupons=pd.read_csv(P/'coupons.csv')
won=lambda n:f'{n:,}원'
with st.container(border=True):
    st.subheader('01  나의 주문')
    shop=st.selectbox('음식점',delivery.restaurant.unique())
    m=menus[(menus.restaurant==shop)&menus.price.notna()].copy(); m=m[~m.category.str.contains('주류',na=False)]; m['label']=m.menu_name+' · '+m.price.astype(int).map(won)+' (#'+m.menu_id.astype(str)+')'; prices=dict(zip(m.label,m.price.astype(int)))
    selected=st.multiselect('주문할 메뉴 (각 1개)',list(prices),key='menu_'+shop)
    food_col,min_col=st.columns(2)
    food=food_col.number_input('현재 음식 금액 (원)',min_value=0,value=sum(prices[x] for x in selected),step=500,key='food_'+shop+'_'+str(selected))
    delivery_min=delivery[(delivery.restaurant==shop)&(delivery.delivery_type!='픽업')].min_order.dropna()
    if len(delivery_min):
        target=int(delivery_min.min()); min_col.metric('기본 배달 최소금액',won(target))
        if target>0:
            st.progress(min(1.0,food/target),text=f'{won(target-food)}만 더 담으면 기본 배달 최소금액 충족!' if food<target else '기본 배달 최소금액 충족')
    member=st.toggle('배민클럽 가입 중',help='회원 배달비 혜택을 반영합니다.')
with st.container(border=True):
    st.subheader('02  추가 메뉴 및 할인')
    extra_mode=st.radio('추가 메뉴 비교',['자동 추천 (사이드·음료 1개)','직접 가격 입력','추가하지 않음'])
    extras=[('추가 없음',0)]
    if extra_mode.startswith('자동'):
        extras += [(r.menu_name,int(r.price)) for r in m.itertuples() if any(k in r.category for k in ['사이드','음료','소스']) and r.price>0]
    elif extra_mode.startswith('직접'):
        x=st.number_input('추가 메뉴 가격',min_value=0,step=500,value=2000)
        if x: extras.append(('직접 입력 메뉴',x))
    c=coupons[coupons.restaurant==shop]; default_discount=int(c.iloc[0].discount) if len(c) else 0; default_min=int(c.iloc[0].min_order) if len(c) else 0
    cols=st.columns(2); discount=cols[0].number_input('할인 금액',min_value=0,value=default_discount,step=500,key='discount_'+shop); threshold=cols[1].number_input('할인 적용 기준',min_value=0,value=default_min,step=500,key='threshold_'+shop)
    d=delivery[delivery.restaurant==shop]; names=list(d.delivery_type)
    allowed=st.multiselect('비교할 수령 방식',names,default=names,key='methods_'+shop)
    applicable=st.multiselect('할인 적용 수령 방식 (실제 앱에서 확인)',names,default=[x for x in names if x in ['알뜰배달','픽업']],key='coupon_'+shop)
    st.caption('할인은 1회만 적용합니다. 픽업 최소금액은 미확인 시 0원으로 가정합니다.')
    methods=[]
    with st.expander('배달비 및 최소 주문금액 수정'):
        for r in d.itertuples():
            if r.delivery_type not in allowed:continue
            st.write('**'+r.delivery_type+'**'); cols=st.columns(3); k=shop+r.delivery_type
            minimum=cols[0].number_input('최소금액',min_value=0,value=int(r.min_order) if pd.notna(r.min_order) else 0,step=500,key=k+'min')
            non=cols[1].number_input('비회원 배달비',min_value=0,value=int(r.nonmember_fee),step=100,key=k+'non')
            mem=cols[2].number_input('회원 배달비',min_value=0,value=int(r.member_fee),step=100,key=k+'mem')
            methods.append(dict(delivery_type=r.delivery_type,min_order=minimum,nonmember_fee=non,member_fee=mem,discount=discount if r.delivery_type in applicable else 0,coupon_min=threshold))
if st.button('최저 결제금액 찾기',type='primary',use_container_width=True):
    st.session_state['show_results']=True
if not st.session_state.get('show_results',False):
    st.stop()
with st.container(border=True):
    st.subheader('03  최저 결제금액')
    if food<=0 or not methods: st.info('음식 금액과 수령 방식을 선택해 주세요.'); st.stop()
    rows=compare(food,extras,methods,member); winners=best(rows)
    if not winners: st.warning('주문 가능한 조합이 없습니다.'); st.stop()
    st.metric('이번 주문 최저가',won(winners[0]['final']))
    for r in winners: st.write(f"**{r['method']} · {r['extra']}** — 음식 {won(r['food'])} + 배달 {won(r['tip'])} − 할인 {won(r['discount'])}")
    summary=[]
    for method in methods:
        rr=[r for r in rows if r['method']==method['delivery_type']]; base=rr[0]; added=best(rr[1:]); summary.append({'수령 방식':method['delivery_type'],'현재 주문':won(base['final']) if base['final'] is not None else '불가 (부족 '+won(base['shortage'])+')','추가 메뉴 최저가':won(added[0]['final']) if added else '—','추천 추가 메뉴':', '.join(dict.fromkeys(r['extra'] for r in added)) if added else '—'})
    st.dataframe(summary,hide_index=True,use_container_width=True)
    with st.expander('전체 계산 결과'):
        st.dataframe(pd.DataFrame(rows).rename(columns={'method':'수령 방식','extra':'추가 메뉴','food':'음식 금액','tip':'배달비','discount':'할인','final':'결제금액','shortage':'부족금액'}),hide_index=True)
with st.container(border=True):
    st.subheader('04  멤버십 경제성')
    c1,c2=st.columns(2); fee=c1.number_input('월 구독료',min_value=0,value=3990,step=10); count=c2.number_input('월 주문 횟수',min_value=0,value=4,step=1)
    n=best(compare(food,extras,methods,False)); y=best(compare(food,extras,methods,True))
    if n and y:
        nv=n[0]['final']; yv=y[0]['final']; a=nv*count; b=yv*count+fee; c1,c2=st.columns(2); c1.metric('미가입 월 지출',won(a)); c2.metric('가입 월 지출',won(b)); gap=a-b
        st.info(f'가입이 월 {won(gap)} 저렴합니다.' if gap>0 else f'미가입이 월 {won(-gap)} 저렴합니다.' if gap<0 else '월 지출이 동일합니다.')
        saving=nv-yv
        st.write(f'월 {fee//saving+1}회 이상 주문하면 가입이 더 저렴합니다.' if saving>0 else '이번 조건에서는 가입으로 1회 주문 비용이 줄지 않습니다.')
    else: st.warning('회원 또는 비회원의 주문 가능 조합이 없어 월 비교가 불가능합니다.')
st.caption('같은 주문 조건이 매번 반복된다고 가정합니다. 실제 할인 반복 사용 가능 여부는 확인이 필요합니다. 조사 데이터 기반 교육용 앱이며 배민과 연동되지 않습니다. 로고: ChatGPT(OpenAI) 활용 제작.')
