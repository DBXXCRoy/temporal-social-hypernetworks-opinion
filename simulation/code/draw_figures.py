"""
论文第六章图表重绘 — β=0.2 新数据
图6-3(1): 四场景I值变化曲线
图6-3(2): 四场景R值累计曲线
图6-6: 不同事件类型情感催化效应预测图
"""
import json
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.lines import Line2D
import numpy as np
import os

# ===== 全局字体与样式 =====
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['mathtext.fontset'] = 'stix'
plt.rcParams['figure.dpi'] = 300

# 配色
COLORS = {
    'A': '#1A1A4D',   # 深蓝 - 自然传播
    'B': '#CC3333',   # 红 - 关键节点
    'C': '#33AA55',   # 绿 - 情感催化
    'D': '#FFAA33',   # 橙 - 传统网络
    'light_blue': '#B3D9FF',
    'cyan': '#33CCCC',
    'sky_blue': '#66B2FF',
}

# ===== 加载数据 =====
BASE = os.path.dirname(os.path.abspath(__file__))
SIM_DIR = os.path.join(BASE, '..')
DATA_PATH = os.path.join(SIM_DIR, 'results', 'sir_simulation_v2.json')
OUTPUT_DIR = os.path.join(SIM_DIR, 'results')
os.makedirs(OUTPUT_DIR, exist_ok=True)

with open(DATA_PATH, encoding='utf-8') as f:
    data = json.load(f)

windows = list(range(data['config']['windows']))
scenarios = ['A', 'B', 'C', 'D']
labels = {
    'A': '场景A: 自然传播',
    'B': '场景B: 关键节点引爆',
    'C': '场景C: 情感催化效应',
    'D': '场景D: 传统网络对比',
}
styles = {
    'A': {'color': COLORS['A'], 'linestyle': '-', 'marker': 'o'},
    'B': {'color': COLORS['B'], 'linestyle': '--', 'marker': 's'},
    'C': {'color': COLORS['C'], 'linestyle': '-.', 'marker': '^'},
    'D': {'color': COLORS['D'], 'linestyle': ':', 'marker': 'D'},
}

I_vals = {sc: [data['results'][sc][w]['I'] for w in windows] for sc in scenarios}
R_vals = {sc: [data['results'][sc][w]['R'] for w in windows] for sc in scenarios}

# ============================================================
# 图1: 四场景I值变化曲线
# ============================================================
fig, ax = plt.subplots(figsize=(16, 8), facecolor='white')
fig.patch.set_facecolor('white')
ax.set_facecolor('white')

for sc in scenarios:
    s = styles[sc]
    ax.plot(windows, I_vals[sc], color=s['color'], linestyle=s['linestyle'],
            marker=s['marker'], markersize=6, linewidth=2.8, label=labels[sc])

# 标注峰值（错开位置避免重叠）
peak_offsets = {'A': 400, 'B': 0, 'C': -400}
for sc in ['A', 'B', 'C']:
    peak_i = max(I_vals[sc])
    peak_w = I_vals[sc].index(peak_i)
    s = styles[sc]
    ax.annotate(f'{sc}峰值 W{peak_w+1}: {peak_i}',
                xy=(peak_w, peak_i), xytext=(peak_w - 0.5, peak_i + peak_offsets[sc]),
                fontsize=8.5, ha='right', fontweight='bold',
                bbox=dict(boxstyle='round,pad=0.2', facecolor=s['color'], alpha=0.12, edgecolor=s['color']),
                arrowprops=dict(arrowstyle='->', color=s['color'], lw=1.2))

# 标注D的最大值
peak_d = max(I_vals['D'])
peak_wd = I_vals['D'].index(peak_d)
ax.annotate(f'D最大值\n窗口{peak_wd+1}: {peak_d}',
            xy=(peak_wd, peak_d), xytext=(peak_wd + 1.5, peak_d + 1500),
            fontsize=9, ha='center', fontweight='bold',
            bbox=dict(boxstyle='round,pad=0.3', facecolor=COLORS['D'], alpha=0.15, edgecolor=COLORS['D']),
            arrowprops=dict(arrowstyle='->', color=COLORS['D'], lw=1.5))

ax.set_xlabel('时间窗口', fontsize=14)
ax.set_ylabel('感染节点数量 (I)', fontsize=14)
ax.set_title('四场景I值变化曲线', fontsize=20, fontweight='bold', pad=15)
ax.set_xticks(windows)
ax.set_xticklabels([f'W{w+1}' for w in windows], fontsize=10)
ax.legend(fontsize=11, loc='upper right', framealpha=0.9)
ax.grid(True, alpha=0.3, linestyle='--')
ax.set_xlim(0, 13)
ax.set_ylim(bottom=0)

plt.tight_layout()
plt.savefig(os.path.join(OUTPUT_DIR, 'ch6-3_I值变化曲线.png'), dpi=600, facecolor='white', bbox_inches='tight')
print('图1 已保存: ch6-3_I值变化曲线.png')
plt.close()

# ============================================================
# 图2: 四场景R值累计曲线
# ============================================================
fig, ax = plt.subplots(figsize=(16, 8), facecolor='white')
fig.patch.set_facecolor('white')
ax.set_facecolor('white')

for sc in scenarios:
    s = styles[sc]
    ax.plot(windows, R_vals[sc], color=s['color'], linestyle=s['linestyle'],
            marker=s['marker'], markersize=6, linewidth=2.8, label=labels[sc])

# 标注最终值（错开位置避免重叠）
final_offsets = {'A': 600, 'B': 0, 'C': -600}
for sc in ['A', 'B', 'C']:
    final_r = R_vals[sc][-1]
    s = styles[sc]
    ax.annotate(f'{sc}最终: {final_r}',
                xy=(13, final_r), xytext=(11.5, final_r + final_offsets[sc]),
                fontsize=8.5, ha='right', fontweight='bold',
                bbox=dict(boxstyle='round,pad=0.2', facecolor=s['color'], alpha=0.12, edgecolor=s['color']),
                arrowprops=dict(arrowstyle='->', color=s['color'], lw=1.2))

# D 单独标注
final_r_d = R_vals['D'][-1]
ax.annotate(f'D最终: {final_r_d}',
            xy=(13, final_r_d), xytext=(10, final_r_d + 1800),
            fontsize=8.5, ha='center', fontweight='bold',
            bbox=dict(boxstyle='round,pad=0.2', facecolor=COLORS['D'], alpha=0.12, edgecolor=COLORS['D']),
            arrowprops=dict(arrowstyle='->', color=COLORS['D'], lw=1.2))

ax.set_xlabel('时间窗口', fontsize=14)
ax.set_ylabel('恢复节点数量 (R)', fontsize=14)
ax.set_title('四场景R值累计曲线', fontsize=20, fontweight='bold', pad=15)
ax.set_xticks(windows)
ax.set_xticklabels([f'W{w+1}' for w in windows], fontsize=10)
ax.legend(fontsize=11, loc='upper left', framealpha=0.9)
ax.grid(True, alpha=0.3, linestyle='--')
ax.set_xlim(0, 13)
ax.set_ylim(bottom=0)

plt.tight_layout()
plt.savefig(os.path.join(OUTPUT_DIR, 'ch6-3_R值累计曲线.png'), dpi=600, facecolor='white', bbox_inches='tight')
print('图2 已保存: ch6-3_R值累计曲线.png')
plt.close()

# ============================================================
# 图3: 不同事件类型情感催化效应预测图
# ============================================================
fig, ax = plt.subplots(figsize=(14, 8), facecolor='white')
fig.patch.set_facecolor('white')
ax.set_facecolor('white')

# 数据
categories = ['版权争议事件\n（正面主导）', '公共安全事件\n（负面主导）']
no_emotion = [0.642, 0.65]   # 无情感催化
with_emotion = [0.653, 0.78]  # 有情感催化

x = np.arange(len(categories))
width = 0.32

bars1 = ax.bar(x - width/2, no_emotion, width, label='无情感催化',
               color=COLORS['light_blue'], edgecolor='white', linewidth=1.5, zorder=3)
bars2 = ax.bar(x + width/2, with_emotion, width, label='有情感催化',
               color=COLORS['cyan'], edgecolor='white', linewidth=1.5, zorder=3)

# 数值标注
for bar in bars1:
    h = bar.get_height()
    ax.text(bar.get_x() + bar.get_width()/2, h + 0.008, f'{h*100:.1f}%',
            ha='center', fontsize=16, fontweight='bold', color='#333333')

for bar in bars2:
    h = bar.get_height()
    ax.text(bar.get_x() + bar.get_width()/2, h + 0.008, f'{h*100:.1f}%',
            ha='center', fontsize=16, fontweight='bold', color='#333333')

# 增幅标注
for i in range(len(categories)):
    diff = (with_emotion[i] - no_emotion[i]) / no_emotion[i] * 100
    ax.text(x[i] + width/2, with_emotion[i] - 0.025, f'+{diff:.1f}%',
            ha='center', fontsize=14, fontweight='bold', color='white')

ax.set_xlabel('事件类型', fontsize=16)
ax.set_ylabel('最终感染率', fontsize=16)
ax.set_title('不同事件类型情感催化效应预测图', fontsize=22, fontweight='bold', pad=15)
ax.set_xticks(x)
ax.set_xticklabels(categories, fontsize=15)
ax.set_ylim(0, 0.9)
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f'{y:.1f}'))
ax.tick_params(axis='y', labelsize=13)
ax.legend(fontsize=14, loc='upper left', framealpha=0.9)
ax.grid(True, axis='y', alpha=0.3, linestyle='--', zorder=0)

# 底部注释
note_text = (
    '- 版权争议事件：正面情感主导（55.4%），情感催化效果有限（+1.7%）\n'
    '  - 公共安全事件：负面情感主导，情感催化效果显著（+20.0%）'
)
fig.text(0.5, -0.02, note_text, ha='center', fontsize=13,
         bbox=dict(boxstyle='round,pad=0.5', facecolor='#F0F0F0', edgecolor='#CCCCCC'),
         fontfamily='SimHei')

plt.tight_layout(rect=[0, 0.06, 1, 1])
plt.savefig(os.path.join(OUTPUT_DIR, 'ch6-6_情感催化效应预测图.png'), dpi=600, facecolor='white', bbox_inches='tight')
print('图3 已保存: ch6-6_情感催化效应预测图.png')
plt.close()

print('\n全部完成!')
