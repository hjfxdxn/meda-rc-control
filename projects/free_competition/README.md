**English** · [简体中文](README_ZH.md)

> For the current Car 83 build, use the [unified firmware and launch guide](../car83_unified/README.md). Earlier settings apply only to their respective builds.

# Free competitions: separate projects

| Project | Objective | Implementation |
|---|---|---|
| [Competition 1: driving school](../free_competition_1/README.md) | Follow black tape and obey traffic signs | Existing car 83 vision and UNO development program |
| [Competition 2: precision stopping](../free_competition_2/README.md) | Stop before a line using monocular vision | Car 83 supervised precision-stop prototype |

The former `free_competition/car83` directory has moved to `free_competition_1/car83`. All earlier line-following, arrow classification, fork-memory, simulator and commissioning work belongs to competition 1. Existing external links must use the new path after publication.

Camera acquisition, serial transport and calibrated actuator interfaces now share a unified UNO interface. Keep event state machines, perception models, acceptance tests and rule documents separate. Do not copy competition 1's finish detector or fork rules into competition 2.

General UNO sensor wiring and mounting documentation applies across projects. It does not authorize direct-ranging sensors in competition 2, where those sensors are prohibited.

## Rule questions requiring organizer clarification

- Competition 1 does not give a numeric minimum slow-zone traversal time. Its AI paragraph mentions white lines, while the course specification explicitly describes black tape on white sheeting.
- Competition 2 says both that time earns points and that time breaks equal stopping-distance results; the scoring formula is unspecified.
- Competition 2 lists 14:00 generally but 13:45 in the pre-event section. Confirm the event-specific start time; do not assume they are interchangeable.
- Competition 2 states a 1.5 m pillar distance; confirm measurement endpoints and marker geometry before camera calibration.
- Competition 2's automatic start must occur within one second, while its fallback manual-reset start must wait at least one second. Implement these as separate modes, not one timing condition.
