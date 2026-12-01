import json

from yt_autopilot.cli import main


def test_script_command_outputs_json(capsys):
    code = main(["script", "--topic", "How DNS Works", "--body-points", "2", "--llm", "offline"])
    assert code == 0
    data = json.loads(capsys.readouterr().out)
    assert data["topic"] == "How DNS Works"
    assert data["hooks"]


def test_seo_command(capsys):
    code = main(["seo", "--topic", "Topic", "--llm", "offline"])
    assert code == 0
    data = json.loads(capsys.readouterr().out)
    assert data["title"]
    assert data["tags"]


def test_upload_command_dry_run(tmp_path, capsys):
    video = tmp_path / "v.mp4"
    video.write_bytes(b"x")
    code = main(["upload", "--video", str(video), "--title", "T", "--tag", "a"])
    assert code == 0
    data = json.loads(capsys.readouterr().out)
    assert data["dry_run"] is True
