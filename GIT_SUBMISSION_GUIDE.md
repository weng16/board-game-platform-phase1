# GitHub / THU GitLab 提交说明

> 本文件提供提交步骤。仓库创建、账号登录和视频上传需要由本人在自己的平台账号中完成。

## 1. 创建仓库

在 GitHub 或 THU GitLab 新建一个**空仓库**，建议名称：`board-game-platform-phase1`。

## 2. 在项目根目录执行命令

```bat
git init
git add .
git commit -m "feat: complete board game platform phase 1"
git branch -M main
git remote add origin 你的仓库地址
git push -u origin main
```

之后每次修改均执行：

```bat
git add .
git commit -m "docs: update phase 1 design and tests"
git push
```

建议在开发过程中形成不少于 3 条有意义的提交记录，例如“完成五子棋规则”“完成围棋提子”“完善文档与测试”。

## 3. 填写报告链接

发布成功后，将下列信息替换到 Word 报告最后一节：

- 代码仓库链接：`https://github.com/你的账号/board-game-platform-phase1`
- 演示视频链接：`清华云盘共享链接`

请确认共享权限允许教师查看。
