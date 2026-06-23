# 本地 Product Demo 后端服务

这个目录用于演示接口自动化框架的完整闭环流程：

1. 调用登录接口获取 token
2. 框架自动把 token 写入 `Authorization` 请求头
3. 调用 Product 新增接口
4. 调用 Product 列表接口，通过 query 参数查询数据
5. 调用 Product 详情接口，通过 path 参数传递 `product_id`
6. 调用 Product 更新接口
7. 调用 Product 删除接口

本地 demo 的接口路径全部使用 `/api/demo/...`。

## 新增文件

```text
demo_server/server.py
demo_server/README.md
resources/api/products.yaml
resources/testdata/products_testdata.yaml
apis/products_api.py
case/test_products_demo.py
```

文件作用：

- `demo_server/server.py`：本地后端服务，包含 token 授权和 Product 增删改查。
- `demo_server/README.md`：当前说明文档。
- `resources/api/products.yaml`：Product 接口定义。
- `resources/testdata/products_testdata.yaml`：Product 测试数据。
- `apis/products_api.py`：Product API 封装类。
- `case/test_products_demo.py`：Product 闭环测试用例。

## 本地环境配置

`resources/config.yaml` 当前只保留 `local_demo` 环境：

```yaml
local_demo:
  base_url: "http://127.0.0.1:8000"
  token_url: "/api/demo/auth/token"
  timeout: 10
  retry: 3
  login_user:
    username: "demo"
    password: "demo"
    grantType: "password"
```

当前默认环境就是：

```yaml
current_env: local_demo
```

`case/test_products_demo.py` 已经加了保护，只有 `current_env=local_demo` 时才会执行。

## 启动服务

在项目根目录执行：

```powershell
python demo_server/server.py
```

启动成功后会监听：

```text
http://127.0.0.1:8000
```

浏览器直接打开 `http://127.0.0.1:8000` 会返回 demo 服务说明。

健康检查接口：

```text
GET /api/demo/health
```

保持这个终端不要关闭。

## 运行闭环用例

另开一个终端，在项目根目录执行：

```powershell
python -m unittest case.test_products_demo -v
```

成功时会看到类似结果：

```text
Ran 5 tests
OK
```

测试执行顺序：

```text
test_a_create  -> 新增产品
test_b_list    -> 查询产品列表
test_c_detail  -> 查询产品详情
test_d_update  -> 更新产品
test_e_delete  -> 删除产品
```

## 授权接口

接口地址：

```text
POST /api/demo/auth/token
```

请求体：

```json
{
  "username": "demo",
  "password": "demo",
  "grantType": "password"
}
```

成功响应：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "token_type": "Bearer",
    "access_token": "demo-token"
  }
}
```

框架会把响应自动拼成：

```text
Bearer demo-token
```

并放到后续请求头：

```text
Authorization: Bearer demo-token
```

## Product 接口

所有 Product 接口都需要带授权头：

```text
Authorization: Bearer demo-token
```

接口列表：

```text
POST   /api/demo/products
GET    /api/demo/products
GET    /api/demo/products/{product_id}
PUT    /api/demo/products/{product_id}
DELETE /api/demo/products/{product_id}
```

新增和更新接口使用 JSON body：

```json
{
  "name": "API-DEMO-Product",
  "sku": "SKU-001",
  "price": 99.9,
  "stock": 100,
  "category": "Electronics",
  "enabled": true,
  "tags": ["demo", "api"],
  "description": "Created by local demo backend"
}
```

列表接口使用 query 参数：

```text
GET /api/demo/products?pageNo=1&pageSize=10&name=API-DEMO&category=Electronics
```

详情、更新、删除接口使用 path 参数：

```text
GET /api/demo/products/P000001
PUT /api/demo/products/P000001
DELETE /api/demo/products/P000001
```

## 响应结构

成功响应统一为：

```json
{
  "code": 200,
  "message": "success",
  "data": {}
}
```

未授权响应：

```json
{
  "code": 401,
  "message": "unauthorized",
  "data": null
}
```

数据不存在响应：

```json
{
  "code": 404,
  "message": "product not found",
  "data": null
}
```

## 注意事项

- 本地 demo 数据保存在内存里，重启 `server.py` 后数据会清空。
- 端口固定为 `8000`，如果端口被占用，需要先关闭占用进程，或修改 `demo_server/server.py` 里的 `PORT`。
- 运行完整框架 `run_case.py` 时，当前只会执行 Product demo 用例。
- 建议本地 demo 单独运行：`python -m unittest case.test_products_demo -v`。
