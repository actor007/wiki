Git分支管理规范
# Git 分支管理规范

## 1. 分支模型
采用 Git Flow 分支模型：
- master/main：生产环境分支，只接受 merge，不允许直接 commit
- develop：开发主分支
- feature/*：功能开发分支，从 develop 分出，完成后 merge 回 develop
- hotfix/*：紧急修复分支，从 master 分出，修复后 merge 回 master 和 develop
- release/*：发布分支

## 2. 分支命名规范
- feature/功能描述，如 feature/user-auth
- hotfix/修复描述，如 hotfix/login-error
- release/版本号，如 release/v1.2.0

## 3. Commit 规范
- feat: 新功能
- fix: 修复bug
- docs: 文档更新
- style: 代码格式调整（不影响功能）
- refactor: 代码重构
- test: 测试相关
- chore: 构建/工具配置相关

## 4. Code Review流程
1. 开发者在 feature 分支完成开发
2. 发起 Merge Request（MR）到 develop
3. 指定至少一位 Reviewer
4. Reviewer 在24小时内完成审查
5. 所有评论解决后合并