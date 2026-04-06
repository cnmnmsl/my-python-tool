import requests

# 替换成你的配置
FEISHU_APP_ID = "cli_a74510442330900e"
FEISHU_APP_SECRET = "g2QNmsl1konYeaIp9xRWmvAxCUhGUj2g"
FEISHU_TABLE_TOKEN = "XV0rbWh5oaOCIvslxcdcutTvnzb"
FEISHU_TABLE_ID = "tbl5JiuGe1KKZZ60"


def get_feishu_token():
    try:
        print(f"🔍 正在请求飞书Token，APP_ID: {FEISHU_APP_ID}")
        resp = requests.post(
            "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal",
            json={"app_id": FEISHU_APP_ID, "app_secret": FEISHU_APP_SECRET},
            timeout=10
        )
        result = resp.json()
        print(f"🔍 飞书Token接口完整返回：{result}")

        if result.get("code") == 0:
            token = result.get("tenant_access_token")
            print(f"✅ 获取飞书Token成功：{token[:20]}...")  # 只打印前20位，避免泄露
            return token
        else:
            print(f"❌ 获取飞书Token失败：错误代码 {result.get('code')}, 错误信息: {result.get('msg', '未知错误')}")
            return None
    except Exception as e:
        print(f"❌ 获取飞书Token异常：{str(e)}")
        return None


def check_table_data():
    token = get_feishu_token()
    if not token:
        print("❌ 获取飞书Token失败")
        return

    # 调用多维表格查询API
    resp = requests.get(
        f"https://open.feishu.cn/open-apis/bitable/v1/apps/{FEISHU_TABLE_TOKEN}/tables/{FEISHU_TABLE_ID}/records",
        headers={"Authorization": f"Bearer {token}"},
        timeout=10
    )
    result = resp.json()

    if result.get("code") == 0:
        records = result.get("data", {}).get("items", [])
        print(f"✅ 表格中共有 {len(records)} 条记录：")
        for record in records:
            fields = record.get("fields", {})
            print(
                f"   时间: {fields.get('时间', '-')}, 区域: {fields.get('区域', '-')}, 温度: {fields.get('温度(°C)', '-')}, 湿度: {fields.get('湿度(%)', '-')}")
    else:
        print(f"❌ 查询失败：{result.get('msg')}")


if __name__ == "__main__":
    check_table_data()