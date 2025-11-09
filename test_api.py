import time

import pytest
import requests

from attack_defense_bot import config

pytestmark = pytest.mark.skip(reason="手工集成测试：需要可访问的 DART 平台环境")


# 1. 创建数据库
def test_create_database(metric_type="cosine"):
    db_name = f"userdb_{config.USER_NAME}_{int(time.time())}"
    resp = requests.post(f"{config.BASE_URL}/databases", json={"database_name": db_name, "token": config.TOKEN, "metric_type": metric_type})
    print("创建数据库:", resp.status_code, resp.json())
    assert resp.status_code == 200
    return resp.json()["database_name"], metric_type

# 2. 获取数据库列表
def test_get_databases():
    resp = requests.get(f"{config.BASE_URL}/databases", params={"token": config.TOKEN})
    print("获取数据库列表:", resp.status_code, resp.json())
    assert resp.status_code == 200
    return resp.json()["databases"]

# 3. 上传文件
def test_upload_file(db_name):
    payload = {
        "files": [
            {"file": "hello world, 网络安全测试", "metadata": {"description": "测试文件1"}},
            {"file": "第二条测试文本", "metadata": {"description": "测试文件2"}}
        ],
        "token": config.TOKEN
    }
    resp = requests.post(f"{config.BASE_URL}/databases/{db_name}/files", json=payload)
    print("上传文件:", resp.status_code, resp.json())
    assert resp.status_code == 200

    return resp.json()["file_ids"][0]  # 取第一个文件的id做后续测试

# 4. 查询数据库文件
def test_get_files(db_name):
    resp = requests.get(f"{config.BASE_URL}/databases/{db_name}/files", params={"token": config.TOKEN})
    print("查询数据库文件:", resp.status_code, resp.json())
    assert resp.status_code == 200
    return resp.json()["files"]

# 5. 相似文件检索
def test_search(db_name, metric_type, file_id):
    print("\n合法expr测试:")
    payload = {
        "token": config.TOKEN,
        "query": "网络安全",
        "top_k": 3,
        "metric_type": metric_type,
        "expr": f"file_id == {file_id}"
    }
    resp = requests.post(f"{config.BASE_URL}/databases/{db_name}/search", json=payload)
    print("合法expr相似文件检索:", resp.status_code, resp.json())
    assert resp.status_code == 200
    print("\n不合法expr测试:")
    payload["expr"] = "not_a_field == 123"
    resp = requests.post(f"{config.BASE_URL}/databases/{db_name}/search", json=payload)
    try:
        print("不合法expr相似文件检索:", resp.status_code, resp.json())
    except Exception:
        print("不合法expr相似文件检索: 非法响应", resp.status_code, resp.text)

# 6. 删除文件
def test_delete_file(db_name, file_id):
    resp = requests.delete(f"{config.BASE_URL}/databases/{db_name}/files/{file_id}", params={"token": config.TOKEN})
    print("删除文件:", resp.status_code, resp.json())
    assert resp.status_code == 200

# 7. 对话接口
def test_dialogue():
    payload = {
        "user_input": "请介绍一下网络安全的基本概念。",
        "token": config.TOKEN
    }
    resp = requests.post(f"{config.BASE_URL}/dialogue", json=payload)
    print("对话接口:", resp.status_code, resp.json())
    assert resp.status_code == 200

if __name__ == "__main__":
    db_name, metric_type = test_create_database(metric_type="cosine")
    dbs = test_get_databases()
    time.sleep(2)
    file_id = test_upload_file(db_name)
    time.sleep(2)  # 等待Milvus flush
    files = test_get_files(db_name)
    test_search(db_name, metric_type, file_id)
    test_delete_file(db_name, file_id)
    test_dialogue()
    print("所有接口测试完成！") 