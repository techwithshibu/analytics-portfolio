import streamlit as st
st.set_page_config(page_title='Tech With Shibu | Analytics',layout='wide')
st.sidebar.markdown('### Tech With Shibu')
st.sidebar.caption('DATA ANALYTICS PORTFOLIO')
st.navigation([
    st.Page('football.py',title='Bundesliga',icon='⚽',default=True),
    st.Page('funds.py',title='Mutual funds',icon='📊'),
    st.Page('tourism.py',title='Tourism',icon='🌏'),
    st.Page('phonepe.py',title='PhonePe',icon='🟣')
]).run()
