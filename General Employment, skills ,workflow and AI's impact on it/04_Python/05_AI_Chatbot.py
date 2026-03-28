import streamlit as st
import pandas as pd
import os

st.set_page_config(page_title="Global AI Labour Impact Explorer", layout="wide", page_icon="🤖")

st.title("🤖 Qlobal Süni İntellekt (AI) & Əmək Bazarı Kəşfiyyatçısı")
st.markdown("Bu sadə və effektiv interaktiv köməkçi (ChatBot) arxa planda təmizlənmiş labor databazamızı (`fact_global_kpis.csv` və `fact_employment.csv`) dincəldir.")

@st.cache_data
def load_data():
    # Current script directory
    current_dir = os.path.dirname(os.path.abspath(__file__))
    # Base directory (Final_Project_AILabour)
    base_dir = os.path.dirname(current_dir)
    db_path = os.path.join(base_dir, "05_DB", "CURATED")
    
    kpis = pd.DataFrame()
    emp = pd.DataFrame()
    
    # Load dataset safely
    try:
        kpi_p = os.path.join(db_path, "fact_global_kpis.csv")
        emp_p = os.path.join(db_path, "fact_employment.csv")
        
        if os.path.exists(kpi_p):
            kpis = pd.read_csv(kpi_p, sep=';', decimal=',', on_bad_lines='skip')
        else:
            st.warning(f"KPI datası tapılmadı: {kpi_p}")
            
        if os.path.exists(emp_p):
            emp = pd.read_csv(emp_p, sep=',', on_bad_lines='skip')
            if 'employment_thousands' in emp.columns:
                emp['employment_thousands'] = pd.to_numeric(emp['employment_thousands'], errors='coerce')
        else:
            st.warning(f"Employment datası tapılmadı: {emp_p}")
            
    except Exception as e:
        st.error(f"Xəta baş verdi: {e}")
        
    return kpis, emp

kpis, emp = load_data()

st.sidebar.header("📊 Dataset Məlumatı")
st.sidebar.text(f"Global KPIs: {len(kpis)} rows")
st.sidebar.text(f"Employment Data: {len(emp)} rows")

st.markdown("### 🌍 Qlobal Əmək Bazarı Xülasəsi")
if not kpis.empty:
    col1, col2, col3 = st.columns(3)
    
    with col1:
        # Analitik qeyd: Riski hesablayarkən yalnız iqtisadi peşələrə fokuslanırıq
        avg_risk = kpis[kpis['AvgAIOE_Score'] > 0]['AvgAIOE_Score'].mean()
        st.metric("Ortalama AI Riski (Həssas)", f"{avg_risk:.2f}")
        
    with col2:
        high_risk_pct = (kpis['AI_Risk_Category'].str.contains("High").sum() / len(kpis)) * 100
        st.metric("Yüksək Riskli Peşələr (%)", f"{high_risk_pct:.1f}%")
        
    with col3:
        # İnflyasiyanın qarşısını almaq: Yalnız 2024 (və ya ən son il) və peşə bazası üzrə cəm
        latest_year = emp['year_key'].max()
        # "Total" və ya "Unclassified" sətirlərini çıxarırıq ki, rəqəm şişməsin
        emp_clean = emp[(emp['year_key'] == latest_year) & (~emp['isco_label'].isin(['Total', 'Unclassified', 'Armed Forces']))]
        total_emp_val = emp_clean['employment_thousands'].sum() / 1000000 # Milyarda çeviririk (Milyon / 1000)
        st.metric(f"Qlobal Məşğulluq ({latest_year})", f"{total_emp_val:.2f} Milyard")

    # Risk Distribution with Custom Colors (Plotly used for better styling)
    st.markdown("#### Risk Kateqoriyalarının Paylanması")
    import plotly.express as px
    
    risk_counts = kpis['AI_Risk_Category'].value_counts().reset_index()
    risk_counts.columns = ['Kateqoriya', 'Sayı']
    
    # Rəng xəritəsi: Yaşıl, Sarı, Qırmızı
    color_map = {
        "Low Risk (Human-centric)": "#28a745",
        "Moderate (Augmentation)": "#ffc107",
        "High Vulnerability (Automation)": "#dc3545"
    }
    
    fig = px.bar(risk_counts, x='Kateqoriya', y='Sayı', color='Kateqoriya',
                 color_discrete_map=color_map,
                 category_orders={"Kateqoriya": ["Low Risk (Human-centric)", "Moderate (Augmentation)", "High Vulnerability (Automation)"]})
    fig.update_layout(showlegend=False, height=350)
    st.plotly_chart(fig, use_container_width=True)

st.markdown("---")
st.markdown("### 🔍 Detallı Peşə Analizi")

job_options = ["Zəhmət olmasa bir peşə seçin..."]
if not kpis.empty:
    unique_jobs = sorted(kpis['isco_label'].dropna().unique().tolist())
    job_options.extend(unique_jobs)

search_term = st.selectbox("Aşağıdakı 9 Qlobal Peşə Kateqoriyasından birini seçin:", options=job_options)

if search_term and search_term != "Zəhmət olmasa bir peşə seçin...":
    st.divider()
    col_a, col_b = st.columns([2, 1])
    
    with col_a:
        st.subheader(f"📊 {search_term}: KPI Göstəriciləri")
        results = kpis[kpis['isco_label'] == search_term]
        st.table(results[['AvgAIOE_Score', 'AvgTechAISkill_Need', 'AvgHumanSkill_Need', 'AI_Risk_Category']])
    
    with col_b:
        st.subheader("🧠 Bacarıq Balansı")
        if not results.empty:
            skill_df = pd.DataFrame({
                "Bacarıq Tipi": ["Texnoloji", "İnsan Mərkəzli"],
                "Həssaslıq": [results.iloc[0]['AvgTechAISkill_Need'], results.iloc[0]['AvgHumanSkill_Need']]
            })
            st.bar_chart(skill_df.set_index("Bacarıq Tipi"))

    st.subheader("📈 Məşğulluq Dinamikası (2010-2025)")

    if not kpis.empty:
        results = kpis[kpis['isco_label'].str.contains(search_term, case=False, na=False)]
        st.dataframe(results, use_container_width=True)
        if len(results) > 0:
            st.success(f"{len(results)} peşə üçün AI Risk nəticələri tapıldı.")
        else:
            st.warning("Bu açar sözə uyğun peşə tapılmadı.")
            
    st.subheader("Məşğulluq (Employment) Həcmi")
    if not emp.empty:
        emp_results = emp[emp['isco_label'].str.contains(search_term, case=False, na=False)]
        if not emp_results.empty:
            summary = emp_results.groupby('year_key')['employment_thousands'].sum().reset_index()
            st.area_chart(summary.set_index('year_key'))
            
            # Additional Insight
            growth = ((summary.iloc[-1]['employment_thousands'] - summary.iloc[0]['employment_thousands']) / summary.iloc[0]['employment_thousands']) * 100
            st.info(f"💡 **Analitik Qeyd:** Bu peşə qrupu son 15 ildə qlobal miqyasda **{growth:.1f}%** nisbətində {'artmışdır' if growth > 0 else 'azalmışdır'}.")
            
st.markdown("---")
st.info("💡 **Power BI İpucu:** Əgər Power BI-da 'Connection Refused' xətası alırsınızsa, `start_chatbot.bat` faylının işlək olduğundan və portun `8501` olduğundan əmin olun.")
st.markdown("*LLM Integration Note: Bu demoda sadə filterləmə istifadə olunub. Real mühitdə (Məsələn: LangChain + OpenAI API) bura təbii dillə tam sərbəst suallar verilə bilər.*")
