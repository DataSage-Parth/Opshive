import pytest

from laboratory.redis_lab import RedisLab


def test_stopped_service_detected():
    with RedisLab("service_stopped") as lab:

        evidence = lab.probe()

        assert evidence["service_running"] is False
        assert evidence["port_matches"] is True
        assert evidence["application_connected"] is False


def test_wrong_port_detected():
    with RedisLab("wrong_port") as lab:

        evidence = lab.probe()

        assert evidence["service_running"] is True
        assert evidence["port_matches"] is False
        assert evidence["application_connected"] is False


def test_stopped_service_recovery():
    with RedisLab("service_stopped") as lab:

        result = lab.apply_runbook(
            "REDIS-STOPPED-01"
        )

        assert result["service_running"] is True
        assert result["application_connected"] is True


def test_wrong_port_recovery():
    with RedisLab("wrong_port") as lab:

        result = lab.apply_runbook(
            "REDIS-PORT-01"
        )

        assert result["port_matches"] is True
        assert result["application_connected"] is True


def test_incorrect_restart_rejected():
    with RedisLab("wrong_port") as lab:

        with pytest.raises(RuntimeError):
            lab.apply_runbook(
                "REDIS-STOPPED-01"
            )

        assert lab.probe()[
            "application_connected"
        ] is False


def test_incorrect_port_fix_rejected():
    with RedisLab("service_stopped") as lab:

        with pytest.raises(RuntimeError):
            lab.apply_runbook(
                "REDIS-PORT-01"
            )


def test_unknown_runbook_rejected():
    with RedisLab("service_stopped") as lab:

        with pytest.raises(ValueError):
            lab.apply_runbook(
                "UNKNOWN-RUNBOOK"
            )


def test_invalid_scenario():
    with pytest.raises(ValueError):
        RedisLab("invalid_scenario")


def test_incident_description():
    with RedisLab("wrong_port") as lab:

        description = lab.describe_incident()

        assert "Redis connection refused" in description
        assert "service port: False" in description


def test_repeated_repair_rejected():
    with RedisLab("service_stopped") as lab:

        lab.apply_runbook(
            "REDIS-STOPPED-01"
        )

        with pytest.raises(RuntimeError):
            lab.apply_runbook(
                "REDIS-STOPPED-01"
            )