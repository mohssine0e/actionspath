"""Unit tests for environment doctor."""

from types import SimpleNamespace

import actionspath.cicd.doctor as doctor

from actionspath.cicd.doctor import (
    check_git,
    check_gh,
    check_actionlint,
    check_act,
    run_doctor,
    detect_os,
)


def test_detect_os():
    os_info = detect_os()
    assert os_info.system in ("Linux", "Darwin", "Windows")
    assert os_info.name in ("linux", "macos", "windows", "unknown")


def test_unsupported_platform_gets_generic_guidance(monkeypatch):
    monkeypatch.setattr(doctor.platform, "system", lambda: "FreeBSD")
    monkeypatch.setattr(doctor.shutil, "which", lambda _tool: None)
    assert doctor._get_platform_os() == "unknown"
    assert "apt" not in doctor.check_git().install_command
    assert "systemctl" not in doctor.check_act().install_command


def test_check_git():
    status = check_git()
    assert status.name == "git"
    assert status.required is True
    # On linux workspace, git is installed
    assert status.installed is True
    assert status.status == "ok"


def test_run_doctor():
    report = run_doctor()
    assert "git" in report.tools
    assert "gh" in report.tools
    assert "actionlint" in report.tools
    assert "act" in report.tools
    assert report.is_ready is True


def test_failed_optional_tool_checks_do_not_appear_ready(monkeypatch):
    monkeypatch.setattr(doctor.shutil, "which", lambda _tool: "/usr/bin/tool")

    def failed_version_or_auth(command, **_kwargs):
        if command == ["docker", "info"]:
            return SimpleNamespace(returncode=0, stdout="", stderr="")
        return SimpleNamespace(returncode=1, stdout="Logged in to github.com\nversion 1.0", stderr="")

    monkeypatch.setattr(doctor.subprocess, "run", failed_version_or_auth)
    assert doctor.check_gh().status == "warning"
    assert doctor.check_actionlint().status == "warning"
    act = doctor.check_act()
    assert act.status == "warning" and act.details["docker_ready"] is True


def test_failed_git_check_blocks_doctor_readiness(monkeypatch):
    monkeypatch.setattr(doctor.shutil, "which", lambda _tool: "/usr/bin/tool")
    monkeypatch.setattr(doctor.subprocess, "run", lambda _command, **_kwargs: SimpleNamespace(returncode=1, stdout="", stderr=""))
    assert doctor.check_git().status == "warning"
    report = doctor.run_doctor()
    assert report.is_ready is False
    assert "installed" in report.summary_message
    assert "Install Git" not in report.summary_message


def test_gh_version_failure_stays_warning_even_when_authenticated(monkeypatch):
    monkeypatch.setattr(doctor.shutil, "which", lambda _tool: "/usr/bin/tool")

    def command_result(command, **_kwargs):
        code = 0 if command == ["gh", "auth", "status"] else 1
        return SimpleNamespace(returncode=code, stdout="", stderr="")

    monkeypatch.setattr(doctor.subprocess, "run", command_result)
    status = doctor.check_gh()
    assert status.status == "warning"
    assert status.details["authenticated"] is True
    assert "version check failed" in status.message
