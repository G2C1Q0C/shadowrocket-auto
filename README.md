# Shadowrocket 自动更新配置

基于 [Johnshall/Shadowrocket-ADBlock-Rules-Forever](https://github.com/Johnshall/Shadowrocket-ADBlock-Rules-Forever) 的 sr_cnip_ad.conf，每日北京时间 09:17（UTC 01:17）下载并重新构建。GitHub 定时任务可能延迟或被停用。

## 部署与使用
1. Settings → Pages → Build and deployment → Source 选择 GitHub Actions。
2. Actions → Update Shadowrocket profile → Run workflow。
3. 工作流成功后，将 https://g2c1q0c.github.io/shadowrocket-auto/sr_google.conf 导入 Shadowrocket，并开启配置自动更新（也可手动更新）。
4. 手机须已有名称完全一致的节点 SSR-美国6中转。

本项目不上传节点凭证或订阅链接；节点名称及路由规则公开。默认保留非 Google 服务的原始代理例外；全部 Google 自定义规则位于 REJECT 之后。不保证覆盖共享域名、IP、SNI 等全部 Google 连接。可选 --strict-ads 会调整非 Google 广告优先级，默认关闭。静态测试不替代手机实测。下载、结构或测试失败时不部署新版本。

本地测试：python build.py --source /path/to/sr_cnip_ad.conf --url https://example.com/sr_google.conf --output /tmp/sr_google.conf
