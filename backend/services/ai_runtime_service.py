from __future__ import annotations

import os
import signal
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


@dataclass
class ProcState:
    process: subprocess.Popen | None = None
    started_at: datetime | None = None
    last_error: str | None = None
    command: list[str] | None = None


class AIRuntimeService:
    """Manage ai_quant_system engine/training subprocesses from backend API."""

    _engine = ProcState()
    _training = ProcState()

    @staticmethod
    def _root_dir() -> Path:
        return Path(__file__).resolve().parents[2]

    @staticmethod
    def _is_running(state: ProcState) -> bool:
        return state.process is not None and state.process.poll() is None

    @classmethod
    def _spawn(cls, command: list[str], *, env_updates: dict[str, str] | None = None) -> subprocess.Popen:
        env = os.environ.copy()
        if env_updates:
            env.update(env_updates)
        return subprocess.Popen(
            command,
            cwd=str(cls._root_dir()),
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    @classmethod
    def start_engine(cls) -> dict:
        if cls._is_running(cls._engine):
            return {"started": False, "message": "AI engine already running", "pid": cls._engine.process.pid}
        cmd = [sys.executable, "-m", "ai_quant_system.main"]
        try:
            proc = cls._spawn(cmd)
            cls._engine = ProcState(process=proc, started_at=datetime.now(timezone.utc), command=cmd)
            return {"started": True, "pid": proc.pid, "command": cmd}
        except Exception as exc:
            cls._engine.last_error = str(exc)
            return {"started": False, "message": str(exc)}

    @classmethod
    def stop_engine(cls) -> dict:
        if not cls._is_running(cls._engine):
            return {"stopped": False, "message": "AI engine is not running"}
        proc = cls._engine.process
        assert proc is not None
        proc.terminate()
        try:
            proc.wait(timeout=8)
        except subprocess.TimeoutExpired:
            proc.kill()
        return {"stopped": True, "pid": proc.pid}

    @classmethod
    def start_training(cls, quick: bool = False) -> dict:
        if cls._is_running(cls._training):
            return {"started": False, "message": "Training already running", "pid": cls._training.process.pid}
        cmd = [sys.executable, "-m", "ai_quant_system.training.train_transformer"]
        env = {"TRAIN_USE_UPSTOX_HISTORY": "false", "FINBERT_LOCAL_ONLY": "true"}
        if quick:
            env.update({"TRAIN_EPOCHS": "3", "TRAIN_BATCH_SIZE": "128"})
        try:
            proc = cls._spawn(cmd, env_updates=env)
            cls._training = ProcState(process=proc, started_at=datetime.now(timezone.utc), command=cmd)
            return {"started": True, "pid": proc.pid, "command": cmd, "quick": quick}
        except Exception as exc:
            cls._training.last_error = str(exc)
            return {"started": False, "message": str(exc)}

    @classmethod
    def stop_training(cls) -> dict:
        if not cls._is_running(cls._training):
            return {"stopped": False, "message": "Training is not running"}
        proc = cls._training.process
        assert proc is not None
        proc.terminate()
        try:
            proc.wait(timeout=8)
        except subprocess.TimeoutExpired:
            proc.kill()
        return {"stopped": True, "pid": proc.pid}

    @classmethod
    def status(cls) -> dict:
        root = cls._root_dir()
        model_path = root / "ai_quant_system" / "transformer_model.pth"
        return {
            "engine": {
                "running": cls._is_running(cls._engine),
                "pid": cls._engine.process.pid if cls._is_running(cls._engine) else None,
                "started_at": cls._engine.started_at.isoformat() if cls._engine.started_at else None,
                "last_error": cls._engine.last_error,
            },
            "training": {
                "running": cls._is_running(cls._training),
                "pid": cls._training.process.pid if cls._is_running(cls._training) else None,
                "started_at": cls._training.started_at.isoformat() if cls._training.started_at else None,
                "last_error": cls._training.last_error,
            },
            "artifacts": {
                "transformer_model_exists": model_path.exists(),
                "transformer_model_path": str(model_path),
                "transformer_model_mtime": (
                    datetime.fromtimestamp(model_path.stat().st_mtime, tz=timezone.utc).isoformat()
                    if model_path.exists()
                    else None
                ),
            },
        }

