from __future__ import annotations

from pathlib import Path

from sqlalchemy import func, select

from nexus_admin_twin_lab.evaluation import EvaluationService
from nexus_admin_twin_lab.evidence import EvidenceService
from nexus_admin_twin_lab.models import Group, GroupMembership, Identity, Ticket
from nexus_admin_twin_lab.scenario import ScenarioService
from nexus_admin_twin_lab.workflow import LicenseCapacitySentinel


def test_all_mvp_scenarios_pass(app, settings):
    with app.state.db.session() as session:
        report = EvaluationService(settings).evaluate_all(session)
    assert report["passed"] is True
    assert report["scenario_count"] == 8
    assert report["passed_count"] == 8


def test_critical_ticket_is_deduplicated_across_repeated_runs(app, settings):
    with app.state.db.session() as session:
        ScenarioService(settings.scenario_dir).activate(session, "license-critical", force=True)
        first = LicenseCapacitySentinel(session, settings).run(
            triggered_by="pytest", scenario_name="license-critical"
        )
        second = LicenseCapacitySentinel(session, settings).run(
            triggered_by="pytest", scenario_name="license-critical"
        )
        ticket_count = session.scalar(select(func.count()).select_from(Ticket))
        ticket = session.scalar(select(Ticket).where(Ticket.dedupe_key == "license-capacity:cato"))
        assert first.status == "succeeded"
        assert second.status == "succeeded"
        assert ticket_count == 1
        assert ticket is not None
        assert len(ticket.notes) == 2
        assert ticket.custom_fields["severity"] == "critical"


def test_response_lost_is_recovered_without_duplicate(app, settings):
    with app.state.db.session() as session:
        ScenarioService(settings.scenario_dir).activate(session, "freshservice-response-lost", force=True)
        run = LicenseCapacitySentinel(session, settings).run(
            triggered_by="pytest", scenario_name="freshservice-response-lost"
        )
        tickets = session.scalars(select(Ticket)).all()
        assert run.status == "succeeded"
        assert run.retry_count >= 1
        assert len(tickets) == 1
        assert next(item for item in run.result["systems"] if item["system_id"] == "cato")["ticket_id"] == tickets[0].id


def test_inactive_members_do_not_consume_capacity(app, settings):
    with app.state.db.session() as session:
        ScenarioService(settings.scenario_dir).activate(session, "inactive-members-excluded", force=True)
        run = LicenseCapacitySentinel(session, settings).run(
            triggered_by="pytest", scenario_name="inactive-members-excluded"
        )
        cato = next(item for item in run.result["systems"] if item["system_id"] == "cato")
        assert cato["assigned_active"] == 470
        assert cato["severity"] == "normal"


def test_evidence_integrity_detection(app, settings):
    with app.state.db.session() as session:
        ScenarioService(settings.scenario_dir).activate(session, "license-critical", force=True)
        run = LicenseCapacitySentinel(session, settings).run(
            triggered_by="pytest", scenario_name="license-critical"
        )
        evidence_path = Path(run.evidence_path)
        valid, errors = EvidenceService.verify(evidence_path)
        assert valid is True
        assert errors == []

        unexpected = evidence_path / "unexpected.txt"
        unexpected.write_text("not part of the evidence manifest\n", encoding="utf-8")
        valid, errors = EvidenceService.verify(evidence_path)
        assert valid is False
        assert "unexpected package file: unexpected.txt" in errors
        unexpected.unlink()

        valid, errors = EvidenceService.verify(evidence_path)
        assert valid is True
        assert errors == []
        sums_path = evidence_path / "sha256sums.txt"
        original_sums = sums_path.read_text(encoding="utf-8")

        sums_path.write_text(original_sums + "malformed checksum entry\n", encoding="utf-8")
        valid, errors = EvidenceService.verify(evidence_path)
        assert valid is False
        assert "invalid checksum entry" in errors

        first_sum = original_sums.splitlines()[0]
        sums_path.write_text(original_sums + first_sum + "\n", encoding="utf-8")
        valid, errors = EvidenceService.verify(evidence_path)
        assert valid is False
        assert any(error.startswith("duplicate checksum entry:") for error in errors)

        sums_path.write_text(original_sums, encoding="utf-8")
        (evidence_path / "result.json").write_text("tampered\n", encoding="utf-8")
        valid, errors = EvidenceService.verify(evidence_path)
        assert valid is False
        assert "hash mismatch: result.json" in errors


def test_recovery_path_resolves_ticket_without_full_lab_reset(app, settings):
    with app.state.db.session() as session:
        ScenarioService(settings.scenario_dir).activate(session, "license-critical", force=True)
        LicenseCapacitySentinel(session, settings).run(
            triggered_by="pytest", scenario_name="license-critical"
        )
        ticket = session.scalar(select(Ticket).where(Ticket.dedupe_key == "license-capacity:cato"))
        assert ticket is not None and ticket.status == "open"

        cato_group = session.scalar(select(Group).where(Group.name == "App_Cato"))
        assert cato_group is not None
        memberships = session.scalars(
            select(GroupMembership).where(GroupMembership.group_id == cato_group.id)
        ).all()
        active_ids = {
            identity.id
            for identity in session.scalars(select(Identity).where(Identity.status == "active")).all()
        }
        active_memberships = [item for item in memberships if item.identity_id in active_ids]
        for membership in active_memberships[450:]:
            session.delete(membership)
        session.flush()

        normal = LicenseCapacitySentinel(session, settings).run(
            triggered_by="pytest", scenario_name="capacity-recovered"
        )
        assert normal.status == "succeeded"
        assert ticket.status == "resolved"
        assert any("Capacity recovered" in note.body for note in ticket.notes)
