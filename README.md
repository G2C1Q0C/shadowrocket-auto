# Shadowrocket 自动更新配置

基于 [Johnshall/Shadowrocket-ADBlock-Rules-Forever](https://github.com/Johnshall/Shadowrocket-ADBlock-Rules-Forever) 的 sr_cnip_ad.conf，每日北京时间 09:17 主更新，12:37 和 15:47 备用更新。若当天已验证发布且构建代码未变，后续定时任务只校验三个文件的哈希，不重复部署。GitHub 定时任务可能延迟、丢失或被停用。

## 部署与使用
1. Settings → Pages → Build and deployment → Source 选择 GitHub Actions。
2. Actions → Update Shadowrocket profile → Run workflow。
3. 工作流成功后，将 https://g2c1q0c.github.io/shadowrocket-auto/sr_google.conf 导入 Shadowrocket，并开启配置自动更新（也可手动更新）。
4. 手机须已有名称完全一致的节点 SSR-美国6中转。

本项目不上传节点凭证或订阅链接；节点名称及路由规则公开。默认保留非 Google 服务的原始代理例外；全部 Google 自定义规则位于 REJECT 之后。不保证覆盖共享域名、IP、SNI 等全部 Google 连接。可选 --strict-ads 会调整非 Google 广告优先级，默认关闭。静态测试不替代手机实测。下载、结构或测试失败时不部署新版本。

本地测试：python build.py --source /path/to/sr_cnip_ad.conf --url https://example.com/sr_google.conf --output /tmp/sr_google.conf

## Google 与 OpenAI 共用固定节点
Shadowrocket 和 Clash 共用相同的固定节点域名名单。为兼容已经安装的 Clash 脚本，继续使用原来的 clash_google.yaml 地址以及 Google 专属节点组；其中同时包含 OpenAI、ChatGPT 等域名。广告拦截仍优先。更新发布后客户端需要刷新对应配置或规则提供器。定时执行时间不是准点保证；如未运行，可在 Actions 手动运行工作流。

## 容错和发布状态
- 上游下载失败自动重试 3 次；构建失败不部署新文件。
- 发布后重新下载三个公开文件，校验 SHA-256；检查失败由后续计划任务补救。
- [公开状态记录](https://g2c1q0c.github.io/shadowrocket-auto/status.json) 包含构建时间、上游版本（若可识别）和文件哈希。
- 定时成功后每周最多写入一次维护记录，降低长期无活动导致计划任务停用的风险；不保证永不被停用。
- 手动 Run workflow 或普通代码提交仍强制构建。无需额外密钥，客户端 URL 不变。
