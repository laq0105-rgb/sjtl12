import streamlit as st
import math

# 1. 页面基本配置
st.set_page_config(page_title="矿热炉补偿推演系统", layout="centered")

# 2. 界面样式优化
st.markdown("""
    <style>
    .main { background-color: #fcfcfc; }
    .stNumberInput, .stSlider { border-radius: 5px; }
    div[data-testid="metric-container"] {
        background-color: #ffffff;
        border: 1px solid #f0f2f6;
        padding: 15px;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.02);
    }
    </style>
    """, unsafe_allow_html=True)

# 3. 标题区
st.markdown("<h2 style='text-align: center; color: #1f2937;'>⚖️ 矿热炉补偿参数自由推演系统</h2>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center; color: #6b7280; font-size: 0.9em;'>输入基本参数，系统自动推演空白项并匹配硬件规格</p>", unsafe_allow_html=True)
st.divider()

# 4. 参数输入区 (居中排列)
with st.container():
    st.markdown("### **一、 系统基本参数输入**")
    col1, col2 = st.columns(2)
    
    with col1:
        s_rated = st.number_input("电炉变额定容量 (kVA)", value=48000, step=1000)
        overload = st.number_input("长期超负荷 (%)", value=30)
        u_hv = st.number_input("高压侧额定电压 (kV)", value=110.0, step=1.0)
        # 联动计算建议值：P = S * (1 + overload%) * 0.85 (典型功率因数)
        p_suggest = s_rated * (1 + overload/100) * 0.85
        p_active = st.number_input("有功功率 (kW)", value=int(p_suggest), step=100)
        
    with col2:
        u_sys_common = st.number_input("二次常用电压 (V)", value=310, step=1)
        u_sys_max = st.number_input("二次最高电压 (V)", value=315, step=1)
        cos_phi1 = st.slider("自然功率因数 cosφ1", 0.40, 0.85, 0.55, 0.01)
        cos_phi2 = st.slider("补偿后功率因数 cosφ2", 0.85, 0.98, 0.90, 0.01)

# 5. 核心推演算法 (无感知自动执行)
# A. 硬件规格自动匹配
reactor_rate = 0.01  # 串联电抗率固定为1%
if u_sys_max <= 315:
    u_cap_n, q_unit = 380, 84.0  #
elif u_sys_max <= 345:
    u_cap_n, q_unit = 400, 90.0  #
else:
    u_cap_n, q_unit = 480, 100.0  # 大容量高压选型

# B. 容量演算
tan_phi1 = math.tan(math.acos(cos_phi1))
tan_phi2 = math.tan(math.acos(cos_phi2))
q_eff = p_active * (tan_phi1 - tan_phi2)  #
# 协议公式：Q安装 = Q有效 * (1 - 电抗率) * (Un^2 / Us^2)
q_inst = q_eff * (1 - reactor_rate) * (u_cap_n**2 / u_sys_common**2)  #

# C. 硬件清单推演
q_step = q_unit * 6  # 单支路容量 (6台并联)
q_phase_inst = q_inst / 3
total_steps_phase = math.ceil(q_phase_inst / q_step)  # 计算所需路数
num_cabinets = math.ceil(total_steps_phase / 6)  # 默认每柜6路
actual_total_q = q_step * total_steps_phase * 3  # 凑整后实配总容量

# D. 电流安全核算
i_step = q_step / (math.sqrt(3) * u_sys_common / 1000)
load_ratio = (i_step / 1800.0) * 100  # 默认1800A真空接触器

# 6. 结果展示区
st.divider()
st.subheader("二、 推演结论与硬件清单")

r1_c1, r1_c2, r1_c3 = st.columns(3)
r1_c1.metric("演算有效容量 (kVar)", f"{q_eff:.0f}")
r1_c2.metric("演算安装总容量 (kVar)", f"{q_inst:.0f}")
r1_c3.metric("匹配电容电压 (Un)", f"{u_cap_n} V")

st.info(f"**自动匹配规格**：系统根据电压自动选择电抗率 {reactor_rate*100:.0f}%，单台电容器规格为 {u_cap_n}V / {q_unit}kVar。")

st.divider()
st.subheader("三、 物理配置与安全校核")

r2_col1, r2_col2 = st.columns(2)
with r2_col1:
    st.markdown("📦 **物理配置清单 (每相)**")
    st.markdown(f"""
    * 建议柜数: **{num_cabinets} 台/相** (共 {num_cabinets*3} 台柜)
    * 投切路数: **{total_steps_phase} 路/相**
    * 单路容量: **{q_step:.0f} kVar** (6台 × {q_unit}kVar)
    * 实配总安装容量: **{actual_total_q:.0f} kVar** (凑整后)
    """)

with r2_col2:
    st.markdown("🛡️ **电气安全核算**")
    status_icon = "✅" if load_ratio < 70 else "⚠️"
    st.markdown(f"""
    * 支路运行电流: **{i_step:.2f} A**
    * 接触器负载率: **{load_ratio:.1f}%** {status_icon} (上限70%)
    * 变压器出力率: **{(p_active / s_rated)*100:.1f}%**
    """)

st.divider()
st.caption("注：演算系统严格遵循锦州世纪通力《内蒙百特方案》第 4.3 节及相关行业标准进行硬件规格自动匹配。")
