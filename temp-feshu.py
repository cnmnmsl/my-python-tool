import requests
import datetime
import time
import re

# ====================== 配置（已根据抓包结果填写） ======================
# 1. 登录配置
LOGIN_USER = "微崇赵宏伟"
LOGIN_PWD = "zhw1226"
BASE_URL = "http://weixin.0531yun.cn"

# 2. 设备配置（根据你页面和抓包结果填写）
DEVICE_CONFIGS = [
    {"device_name": "二期温湿度记录仪1", "area": "B3000区域", "devAddr": "33013377"},
    {"device_name": "二期温湿度记录仪1", "area": "电子装配间", "devAddr": "33013157"},
    {"device_name": "二期温湿度记录仪2", "area": "C3000区域", "devAddr": "33013389"},
]

# 3. 查询接口配置（从抓包结果提取）
QUERY_API_BASE = "http://weixin.0531yun.cn/data/gethistorydata"

# 4. 飞书配置（已填好，无需修改）
FEISHU_APP_ID = "cli_a74510442330900e"
FEISHU_APP_SECRET = "g2QNmsl1konYeaIp9xRWmvAxCUhGUj2g"
FEISHU_TABLE_TOKEN = "XV0rbWh5oaOCIvslxcdcutTvnzb"
FEISHU_TABLE_ID = "tbl5JiuGe1KKZZ60"

# 5. 同步间隔yin
CRON_INTERVAL = 5


# ===========================================================================

def login_renke():
    """登录并返回带登录态的session"""
    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Referer": f"{BASE_URL}/login",
        "Origin": BASE_URL,
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        "X-Requested-With": "XMLHttpRequest"
    })

    try:
        # 1. 访问登录页
        session.get(f"{BASE_URL}/login", timeout=20)
        # 2. 提交登录（参数名已修正为 loginName）
        login_resp = session.post(
            f"{BASE_URL}/login",
            data={"loginName": LOGIN_USER, "password": LOGIN_PWD},
            allow_redirects=True,
            timeout=20
        )
        # 3. 验证登录
        if "登录成功" in login_resp.text:
            print("✅ 登录成功！")
            return session
        else:
            print("❌ 登录失败")
            return None
    except Exception as e:
        print(f"❌ 登录异常：{str(e)}")
        return None


def query_device_data(session, device_cfg):
    """模拟查询接口，提取温湿度"""
    device_name = device_cfg["device_name"]
    area = device_cfg["area"]
    devAddr = device_cfg["devAddr"]

    try:
        # 1. 构造查询参数（时间为今天）
        today = datetime.datetime.now().strftime("%Y-%m-%d")
        beginTime = f"{today} 00:00"
        endTime = f"{today} 23:59"
        timestamp = int(time.time() * 1000)  # 生成防缓存时间戳

        # 2. 构造查询URL
        query_url = (
            f"{QUERY_API_BASE}?devAddr={devAddr}&termPos=1"
            f"&beginTime={beginTime}&endTime={endTime}&_={timestamp}"
        )
        print(f"\n🔍 正在查询【{area}】的数据：{query_url}")

        # 3. 发送查询请求
        resp = session.get(query_url, timeout=20)
        resp.raise_for_status()
        result = resp.json()

        # 4. 提取温湿度（取最新一条数据）
        if result.get("code") == 1000 and "data" in result and len(result["data"]) > 0:
            latest_data = result["data"][-1]  # 取最后一条（最新）
            temp = float(latest_data["temp"])
            humi = float(latest_data["humidity"])
            print(f"✅ 【{area}】提取成功：温度 {temp:.2f}℃，湿度 {humi:.2f}%")
            return temp, humi
        else:
            raise Exception(f"查询失败：{result.get('message', '未知错误')}")

    except Exception as e:
        print(f"❌ 【{area}】查询失败：{str(e)}")
        return None, None


def get_feishu_token():
    """获取飞书接口Token"""
    try:
        resp = requests.post(
            "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal",
            json={"app_id": FEISHU_APP_ID, "app_secret": FEISHU_APP_SECRET},
            timeout=10
        )
        return resp.json().get("tenant_access_token")
    except Exception as e:
        print(f"❌ 飞书Token获取失败：{str(e)}")
        return None


def write_to_feishu(area, temp, humi):
    """写入飞书多维表格（时间字段已修正为Unix时间戳）"""
    if not temp or not humi:
        print(f"⚠️ [{area}] 无有效数据，跳过写入")
        return False

    print(f"🔍 正在为 [{area}] 获取飞书Token...")
    token = get_feishu_token()
    if not token:
        print(f"❌ [{area}] 获取飞书Token失败，跳过写入")
        return False
    print(f"✅ [{area}] 获取飞书Token成功")

    try:
        # 转换当前时间为Unix时间戳（毫秒），适配飞书日期时间字段
        now = datetime.datetime.now()
        unix_timestamp_ms = int(now.timestamp() * 1000)  # 转换为毫秒
        print(
            f"🔍 正在向飞书多维表写入数据：时间={now.strftime('%Y-%m-%d %H:%M:%S')} (Unix时间戳: {unix_timestamp_ms}), 区域={area}, 温度={round(temp, 2)}, 湿度={round(humi, 2)}")

        resp = requests.post(
            f"https://open.feishu.cn/open-apis/bitable/v1/apps/{FEISHU_TABLE_TOKEN}/tables/{FEISHU_TABLE_ID}/records",
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            json={"fields": {
                "时间": unix_timestamp_ms,  # 修正为Unix时间戳
                "区域": area,
                "温度": round(temp, 2),
                "湿度": round(humi, 2)
            }},
            timeout=10
        )
        result = resp.json()
        print(f"🔍 飞书接口完整返回：{result}")

        if result.get("code") == 0:
            print(f"✅ [{area}] 同步飞书成功！数据已写入表格。")
            return True
        else:
            print(f"❌ [{area}] 同步飞书失败：错误代码 {result.get('code')}, 错误信息: {result.get('msg', '未知错误')}")
            return False
    except Exception as e:
        print(f"❌ [{area}] 同步飞书异常：{str(e)}")
        return False
def main():
    print("===== 温湿度同步程序启动 =====")
    print(f"同步时间：{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"同步间隔：{CRON_INTERVAL}秒")
    print(f"监控设备数：{len(DEVICE_CONFIGS)}个\n")

    session = login_renke()
    if not session:
        print("❌ 登录失败，程序退出")
        return

    while True:
        try:
            for cfg in DEVICE_CONFIGS:
                temp, humi = query_device_data(session, cfg)
                write_to_feishu(cfg["area"], temp, humi)
                time.sleep(2)

            print(f"\n----- 等待{CRON_INTERVAL}秒后下次同步 -----")
            time.sleep(CRON_INTERVAL)
            # 每轮同步后重新登录，避免会话过期
            session = login_renke() or session

        except KeyboardInterrupt:
            print("\n🛑 程序被手动停止")
            break
        except Exception as e:
            print(f"\n⚠️ 同步循环异常：{str(e)}，10秒后重试...")
            time.sleep(10)
            session = login_renke() or session


if __name__ == "__main__":
    main()