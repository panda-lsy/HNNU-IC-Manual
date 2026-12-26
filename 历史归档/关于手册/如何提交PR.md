# 如何提交 PR

本页保留历史地址，提交方式已同步至[现行指南](../../关于/如何提交PR.md)。

欢迎为 HNNU-Wiki 补充教程、竞赛经验和校园信息。通过 Pull Request（PR）提交修改，由维护者审核后合并到现行仓库。请先安装 Git，参考 [Git 简介](../../技术栈/工具箱/Git.md)。

**本项目当前仓库：[panda-lsy/HNNU-IC-Manual](https://github.com/panda-lsy/HNNU-IC-Manual)；目标分支：`main`。**

---

### **1. Fork 目标仓库**

1. 打开 [HNNU-IC-Manual](https://github.com/panda-lsy/HNNU-IC-Manual)。
2. 点击右上角 **Fork**，选择自己的 GitHub 账号。如果已有同一项目的 Fork，可以使用已有 Fork，后续务必将 upstream 指向本项目当前仓库。

### **2. 克隆你的 Fork 到本地**

将示例中的 `YOUR_GITHUB_NAME` 替换为自己的 GitHub 用户名。

```bash
git clone https://github.com/YOUR_GITHUB_NAME/HNNU-IC-Manual.git
cd HNNU-IC-Manual
```

### **3. 添加远程上游仓库（可选但推荐）**

```bash
git remote add upstream https://github.com/panda-lsy/HNNU-IC-Manual.git
git remote -v
```

若已存在名为 upstream 的远端，先检查地址；仅当它不是当前项目时执行 `git remote set-url upstream https://github.com/panda-lsy/HNNU-IC-Manual.git`。不要将历史上游仓库误选为本项目的贡献目标。

### **4. 创建新分支**

```bash
git fetch upstream
git switch main
git merge --ff-only upstream/main
git switch -c docs/update-handbook
```

如快进失败，先检查自己 main 上的修改，不要强制重置或覆盖。

### **5. 修改代码并提交**

按 [贡献指南](../../CONTRIBUTING.md) 使用中文文件名（Git、Python、AI 等技术专名可以保留）。新增公开文章时更新 `SUMMARY.md` 与 `site-manifest.json`；新增图片或 PDF 先确认发布权并更新白名单。只提交自己实际改动的文件：

```bash
git status
git diff
git add -- "技术栈/快速开始/Python入门.md"
git commit -m "docs: 补充 Python 入门示例"
```

不要提交个人敏感资料、账号密钥、未授权课件或旧私人历史文件。

### **6. 推送分支到你的 Fork**

```bash
git push -u origin docs/update-handbook
```

### **7. 创建 Pull Request**

1. 在自己 Fork 的分支页面点击 **Compare & pull request**，或打开 [当前仓库的 Pull Requests](https://github.com/panda-lsy/HNNU-IC-Manual/pulls)。
2. 在 **Compare across forks** 中确认 **base repository = panda-lsy/HNNU-IC-Manual、base = main**，**head repository = 你的 Fork、compare = docs/update-handbook**。尤其注意不要误选历史上游仓库。
3. 写明修改内容、原因、适用学年和资料来源；如有截图请检查可公开性。
4. 点击 **Create pull request**。

### **8. 等待审核**

维护者会审核内容并根据需要提出反馈。更新同一分支即可同步到原 PR。请检查自动构建是否通过，确保目录、链接、图片正确。

### **9. 同步最新代码（如需更新 PR）**

在自己的贡献分支合并当前手册的更新，避免强制推送：

```bash
git switch docs/update-handbook
git fetch upstream
git merge upstream/main
git push origin docs/update-handbook
```

出现冲突时先解决并检查差异。

### **关键注意事项**

- 一个 PR 尽量只处理一个主题，保留原作者署名及可核验出处。
- 现行文档目录与文件名使用中文，历史内容统一归入 `历史归档/`，不要另建拼音冗余目录。
- 提交前可运行 `git status`、`git diff --check`，确认 CI 检查成功。
- 有疑问请在 [Issues](https://github.com/panda-lsy/HNNU-IC-Manual/issues) 或 PR 评论中交流。
