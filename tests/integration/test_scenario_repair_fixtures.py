"""Known-good and plausible wrong repairs for course scenarios."""

import pytest

from actionspath.cicd.workspace import WorkspaceManager
from actionspath.content.loader import load_chapter
from actionspath.scenarios.engine import ScenarioEngine


@pytest.mark.parametrize("chapter,scenario_id,old,good,bad", [
    (1, "fix-missing-trigger", "name: Build and Test", "name: Build and Test\non: [push]", "name: Build and Test\non: [workflow_dispatch]"),
    (2, "fix-circular-dependency", "  build:\n    needs: test", "  build:", "  build:\n    needs: missing"),
    (2, "fix-undefined-dependency", "needs: compile-app", "needs: build", "needs: missing"),
    (3, "fix-step-definition", "- name: Run Pytest", "- name: Run Pytest\n        run: pytest", "- name: Run Pytest\n        run: echo test"),
    (3, "fix-jobs-key", "jobs: {}", "jobs:\n  build:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo 'Build complete'", "jobs:\n  other:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo 'Build complete'"),
    (4, "enforce-main-branch-condition", "  deploy:\n    needs: test", "  deploy:\n    if: github.ref_name == 'main'\n    needs: test", "  deploy:\n    if: github.ref_name != 'main'\n    needs: test"),
    (5, "fix-missing-step-id", "- name: Determine Version", "- name: Determine Version\n        id: versioner", "- name: Determine Version\n        id: wrong-step"),
    (5, "migrate-deprecated-set-output", 'echo "::set-output name=status::success"', 'echo "status=success" >> "$GITHUB_OUTPUT"', 'echo "status=success" >> "$GITHUB_ENV"'),
    (6, "fix-invalid-runner-label", "runs-on: ubuntu", "runs-on: ubuntu-latest", "runs-on: ubuntu-maybe"),
    (6, "fix-self-hosted-label-format", 'runs-on: "self-hosted, linux, gpu"', "runs-on: [self-hosted, linux, gpu]", "runs-on: [self-hosted, linux]"),
    (7, "fix-matrix-context-reference", "env.node-version", "matrix.node-version", "matrix.os"),
    (7, "disable-matrix-fail-fast", "  test:\n    strategy:", "  test:\n    strategy:\n      fail-fast: false", "  test:\n    strategy:\n      fail-fast: true"),
    (8, "fix-container-os-compatibility", "runs-on: macos-latest", "runs-on: ubuntu-latest", "runs-on: windows-latest"),
    (8, "add-container-registry-credentials", "image: ghcr.io/acme-corp/toolchain:v2", "image: ghcr.io/acme-corp/toolchain:v2\n      credentials:\n        username: ${{ github.actor }}\n        password: ${{ secrets.GITHUB_TOKEN }}", "image: ghcr.io/acme-corp/toolchain:v2\n      credentials:\n        username: ${{ github.actor }}"),
    (9, "fix-missing-service-port", "image: redis:7-alpine", "image: redis:7-alpine\n        ports: ['6379:6379']", "image: redis:7-alpine\n        ports: ['6380:6379']"),
    (9, "add-postgres-healthcheck", "image: postgres:16-alpine", "image: postgres:16-alpine\n        options: >-\n          --health-cmd pg_isready --health-interval 10s --health-timeout 5s --health-retries 5", "image: postgres:16-alpine\n        options: --health-cmd pg_isready"),
    (10, "fix-cache-key-syntax", "hashFiles(package-lock.json)", "hashFiles('package-lock.json')", "hashFiles('wrong-lock.json')"),
    (10, "enable-setup-python-cache", 'python-version: "3.12"', 'python-version: "3.12"\n          cache: pip', 'python-version: "3.12"\n          cache: npm'),
    (11, "fix-missing-needs-on-download", "  deploy:\n    runs-on", "  deploy:\n    needs: build\n    runs-on", "  deploy:\n    needs: missing\n    runs-on"),
    (12, "fix-release-permissions", "  release:\n    runs-on", "  release:\n    permissions:\n      contents: write\n    runs-on", "  release:\n    permissions:\n      contents: read\n    runs-on"),
    (12, "restrict-trigger-to-version-tags", "  push:\n", "  push:\n    tags: ['v*']\n", "  push:\n    branches: [main]\n"),
    (13, "fix-ghcr-packages-permission", "  publish:\n    runs-on", "  publish:\n    permissions:\n      contents: read\n      packages: write\n    runs-on", "  publish:\n    permissions:\n      contents: read\n      packages: read\n    runs-on"),
    (13, "add-docker-login-step", "- uses: docker/build-push-action@v5", "- uses: docker/login-action@v3\n        with:\n          registry: ghcr.io\n          username: ${{ github.actor }}\n          password: ${{ secrets.GITHUB_TOKEN }}\n      - uses: docker/build-push-action@v5", "- uses: docker/login-action@v3\n        with:\n          registry: ghcr.io\n      - uses: docker/build-push-action@v5"),
    (14, "ignore-documentation-paths", "branches: [main]", "branches: [main]\n    paths-ignore: ['docs/**', '**.md']", "branches: [main]\n    paths-ignore: ['docs/**']"),
    (14, "add-conditional-job-filter", "  api-tests:\n    runs-on", "  api-tests:\n    needs: changes\n    if: needs.changes.outputs.api == 'true'\n    runs-on", "  api-tests:\n    if: needs.changes.outputs.api == 'true'\n    runs-on"),
    (15, "enable-pr-cancel-in-progress", "on: [pull_request]", "on: [pull_request]\nconcurrency:\n  group: ${{ github.workflow }}-${{ github.ref }}\n  cancel-in-progress: true", "on: [pull_request]\nconcurrency:\n  group: all-runs\n  cancel-in-progress: true"),
    (15, "serialize-production-deploy", "  deploy:\n    runs-on", "  deploy:\n    concurrency:\n      group: production-deploy\n      cancel-in-progress: false\n    runs-on", "  deploy:\n    concurrency:\n      group: production-deploy\n      cancel-in-progress: true\n    runs-on"),
    (17, "attach-production-environment", "  deploy:\n    runs-on", "  deploy:\n    environment: production\n    runs-on", "  deploy:\n    environment: staging\n    runs-on"),
    (17, "add-dynamic-environment-url", "environment: staging", "environment:\n      name: staging\n      url: ${{ steps.deploy.outputs.site_url }}", "environment:\n      name: staging\n      url: https://example.invalid"),
    (18, "fix-missing-id-token-permission", "contents: read", "contents: read\n      id-token: write", "contents: read\n      id-token: read"),
    (19, "fix-codeql-permissions", "contents: read", "contents: read\n  security-events: write", "contents: read\n  security-events: read"),
    (20, "add-harden-runner-step", "- uses: actions/checkout@v4", "- uses: step-security/harden-runner@v2\n        with:\n          egress-policy: audit\n      - uses: actions/checkout@v4", "- uses: actions/checkout@v4\n      - uses: step-security/harden-runner@v2\n        with:\n          egress-policy: audit"),
    (21, "fix-missing-workflow-call-trigger", "  push:\n", "  push:\n  workflow_call:\n", "  push:\n  workflow_dispatch:\n"),
    (21, "add-secrets-inherit-to-caller", "  call-shared:\n    uses:", "  call-shared:\n    secrets: inherit\n    uses:", "  call-shared:\n    secrets: {}\n    uses:"),
    (25, "fix-act-runner-image-compatibility", "runs-on: linux", "runs-on: ubuntu-latest", "runs-on: ubuntu-maybe"),
    (25, "mock-environment-secrets", "- name: Verify Secret Presence", "- name: Verify Secret Presence\n        env:\n          CI_TOKEN: ${{ secrets.CI_TOKEN }}", "- name: Verify Secret Presence\n        env:\n          API_KEY: ${{ secrets.CI_TOKEN }}"),
    (26, "filter-pr-only-comments", "  test:\n    runs-on", "  test:\n    if: github.event.issue.pull_request && startsWith(github.event.comment.body, '/test')\n    runs-on", "  test:\n    if: github.event.issue.pull_request\n    runs-on"),
    (26, "enforce-chatops-rbac", "startsWith(github.event.comment.body, '/deploy')", "startsWith(github.event.comment.body, '/deploy') && (github.event.comment.author_association == 'MEMBER' || github.event.comment.author_association == 'OWNER')", "startsWith(github.event.comment.body, '/deploy') && github.event.comment.author_association == 'MEMBER'"),
    (26, "enforce-chatops-rbac", "startsWith(github.event.comment.body, '/deploy')", "startsWith(github.event.comment.body, '/deploy') && (github.event.comment.author_association == 'OWNER' || github.event.comment.author_association == 'MEMBER')", "startsWith(github.event.comment.body, '/deploy') && (github.event.comment.author_association == 'OWNER' && github.event.comment.author_association == 'MEMBER')"),
])
def test_repair_and_wrong_alternative(tmp_path, chapter, scenario_id, old, good, bad):
    scenario = next(item for item in load_chapter(chapter)["scenarios"] if item["id"] == scenario_id)
    engine = ScenarioEngine(workspace_manager=WorkspaceManager(tmp_path))
    assert engine.start_scenario({**scenario, "_chapter_num": chapter}).success
    target = engine.current_context.workflow_path
    starter = target.read_text()
    assert old in starter
    target.write_text(starter.replace(old, bad))
    assert not engine.validate_solution().success, (chapter, scenario_id, "wrong repair passed")
    target.write_text(starter.replace(old, good))
    result = engine.validate_solution()
    assert result.success, (chapter, scenario_id, result.message)
