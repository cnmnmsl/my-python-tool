import pandas as pd
import re
import matplotlib.pyplot as plt
from matplotlib import dates as mdates


# ------------------------------
# 1. 读取并处理区域 A 和区域 C 的标准表格
# ------------------------------
def read_standard_excel(file_path, area_name):
    """读取标准格式的 Excel（列：节点名称、温度、湿度、记录时间）"""
    df = pd.read_excel(file_path, sheet_name=0, dtype={'温度': float, '湿度': float})
    # 确保列名正确
    df.columns = df.columns.str.strip()
    # 选取所需列
    df = df[['记录时间', '温度', '湿度']].copy()
    df['区域'] = area_name
    # 转换记录时间为 datetime
    df['记录时间'] = pd.to_datetime(df['记录时间'])
    return df


# ------------------------------
# 2. 读取并处理区域 B 的特殊格式（单列文本）
# ------------------------------
def read_area_b(file_path, area_name):
    """读取区域B的文本格式文件，解析温度、湿度、记录时间"""
    # 读取所有行，假设数据在第一个 sheet 的第一列
    df_raw = pd.read_excel(file_path, sheet_name=0, header=None)
    text_data = df_raw.iloc[:, 0].astype(str).tolist()

    # 正则表达式提取温度、湿度、时间
    pattern = re.compile(r'温度(\d+\.\d+)\s+湿度(\d+\.\d+)\s+记录时间(\d{4}-\d{2}-\d{2} \d{2}:\d{2})')

    records = []
    for line in text_data:
        match = pattern.search(line)
        if match:
            temp = float(match.group(1))
            hum = float(match.group(2))
            dt = pd.to_datetime(match.group(3))
            records.append([dt, temp, hum])

    df = pd.DataFrame(records, columns=['记录时间', '温度', '湿度'])
    df['区域'] = area_name
    return df


# ------------------------------
# 3. 读取所有数据（使用 .xlsx 文件）
# ------------------------------
base_path = 'E:/desktop/'
print("读取数据...")
df_a = read_standard_excel(base_path + '区域A.xlsx', 'A')
df_c = read_standard_excel(base_path + '区域C.xlsx', 'C')
df_b = read_area_b(base_path + '区域B.xlsx', 'B')

# 合并
df_all = pd.concat([df_a, df_b, df_c], ignore_index=True)
print(f"合并后总行数：{len(df_all)}")

# 按时间排序（可选）
df_all.sort_values('记录时间', inplace=True)

# ------------------------------
# 4. 保存合并后的数据到新的 Excel 文件
# ------------------------------
output_excel = base_path + '温湿度汇总.xlsx'
with pd.ExcelWriter(output_excel, engine='openpyxl') as writer:
    df_all.to_excel(writer, sheet_name='汇总数据', index=False)
    # 可选：为每个区域单独保存一份
    for area in ['A', 'B', 'C']:
        df_area = df_all[df_all['区域'] == area]
        df_area.to_excel(writer, sheet_name=f'区域{area}', index=False)

print(f"合并数据已保存到 {output_excel}")

# ------------------------------
# 5. 绘图
# ------------------------------
# 设置全局字体
plt.rcParams['font.sans-serif'] = ['SimHei']  # 支持中文
plt.rcParams['axes.unicode_minus'] = False

# 定义上下限
temp_min, temp_max = 21, 23
hum_min, hum_max = 40, 60

# 为每个区域分配不同颜色
colors = {'A': 'red', 'B': 'blue', 'C': 'green'}

# ------------------------------
# 温度图
# ------------------------------
plt.figure(figsize=(14, 6))
for area, color in colors.items():
    df_area = df_all[df_all['区域'] == area].sort_values('记录时间')
    plt.plot(df_area['记录时间'], df_area['温度'], color=color, label=f'区域{area}', linewidth=1, alpha=0.7)
# 添加上下限
plt.axhline(y=temp_min, color='gray', linestyle='--', label=f'温度下限 {temp_min}℃')
plt.axhline(y=temp_max, color='gray', linestyle='--', label=f'温度上限 {temp_max}℃')

plt.xlabel('时间')
plt.ylabel('温度 (℃)')
plt.title('各区域温度变化趋势')
plt.legend()
plt.grid(True, linestyle=':', alpha=0.6)

# 优化时间刻度
plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%m-%d %H:%M'))
plt.gcf().autofmt_xdate()  # 自动旋转日期标签

plt.tight_layout()
plt.savefig(base_path + '温度趋势图.png', dpi=300)
plt.show()

# ------------------------------
# 湿度图
# ------------------------------
plt.figure(figsize=(14, 6))
for area, color in colors.items():
    df_area = df_all[df_all['区域'] == area].sort_values('记录时间')
    plt.plot(df_area['记录时间'], df_area['湿度'], color=color, label=f'区域{area}', linewidth=1, alpha=0.7)
plt.axhline(y=hum_min, color='gray', linestyle='--', label=f'湿度下限 {hum_min}%')
plt.axhline(y=hum_max, color='gray', linestyle='--', label=f'湿度上限 {hum_max}%')

plt.xlabel('时间')
plt.ylabel('湿度 (%)')
plt.title('各区域湿度变化趋势')
plt.legend()
plt.grid(True, linestyle=':', alpha=0.6)

plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%m-%d %H:%M'))
plt.gcf().autofmt_xdate()
plt.tight_layout()
plt.savefig(base_path + '湿度趋势图.png', dpi=300)
plt.show()

print("图表已保存为 温度趋势图.png 和 湿度趋势图.png（均在 E:/desktop/ 目录下）")