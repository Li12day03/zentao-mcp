# 禅道 MCP

禅道 Bug 的 MCP 服务。用来查看指派给自己的 Bug、读取 Bug 详情，并在修改完成后确认和标记已解决。

它按 MCP 协议提供接口，Cursor、Codex 以及其他支持 MCP 的客户端都可以连接。

## 启动

在这台电脑上执行：

```bash
cp .env.example .env
uv sync
uv run python main.py
```

`.env` 里填写禅道地址等默认配置。启动后会看到地址，例如 `http://你的电脑IP:8000/mcp`。

这台电脑需要保持开机，并且这个进程一直在跑。

## 连接

其他人不用拉代码，在自己的 `~/.cursor/mcp.json` 里加上：

```json
{
  "mcpServers": {
    "zentao": {
      "url": "http://你的电脑IP:8000/mcp",
      "headers": {
        "X-Zentao-Url": "http://你的禅道地址",
        "X-Zentao-Account": "自己的账号",
        "X-Zentao-Password": "自己的密码",
        "X-Zentao-Product-Id": "15",
        "X-Zentao-Resolve-Comment": "false",
        "X-Zentao-Auto-Resolve-Bug": "false"
      }
    }
  }
}
```

`url` 换成启动时打印的地址。账号和密码必须填写。禅道地址、产品 ID、备注开关、自动解决开关不填时，使用服务端 `.env` 的默认值。

保存后，在 Cursor 的 MCP 设置里启用 `zentao`。

## 怎么改 Bug

1. 在 Cursor 里指定要处理的 Bug。
2. Cursor 读取 Bug 详情并修改代码。
3. 修改完成后，后台展示：

```text
BUG ID：7253
标题：xxx
原因：xxx
解决方法：xxx
```

4. Cursor 询问修改是否正确。不正确就重新修改。
5. 确认正确后：
   - `X-Zentao-Auto-Resolve-Bug=true` 时，自动标记已解决
   - 默认 `false` 时，再询问是否由程序标记已解决；如果选择自己手动点，程序不会改禅道状态
6. 是否把原因和解决方法写入禅道备注，由 `X-Zentao-Resolve-Comment` 决定，默认不写入。
7. 以上完成后，Cursor 询问是否处理下一个 Bug。

未经确认时，不会把 Bug 标记为已解决。

## 测试

```bash
uv run python tests/test_bug_flow.py
```
