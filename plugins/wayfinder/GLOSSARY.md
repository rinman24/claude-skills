# Wayfinder

Wayfinder charts the way to one destination and publishes a design document. It never builds.

## Language

**Map**:
Wayfinder's record of the way to one destination: `map.md` and the ticket files inside its boundary.
_Avoid_: local board

**Ticket**:
One question or manual step on a map; its Kind is grilling, research, prototype or errand.
_Avoid_: issue, story, card

**Decision ticket**:
A ticket whose resolution is recorded as a decision on the map; any Kind except errand.
_Avoid_: work item, task

**Errand**:
A ticket for a manual step that unblocks a decision; it decides nothing itself.
_Avoid_: task, chore

**Design document**:
Wayfinder's published output for one map: the destination's behaviours, the decisions, and the increments that reach them; the Published Language `design-to-board` reads.
_Avoid_: spec, plan, deliverable

**Cleared**:
The design document's state in which `design-to-board` may read it; its opposite is revising.
_Avoid_: done, ready, final, approved

**Subsystem**:
Löwy's architectural unit: up to three Managers with the Engines and ResourceAccess components behind them.
_Avoid_: slice, vertical slice

**Increment**:
squadra's unit of delivery, as wayfinder charts it in a map and lists it in the design document. Attributes as squadra defines them: _Vertical_, _Foundation_.
_Avoid_: infrastructure increment

**Behaviour**:
One line of a map's destination, numbered B<n>, observable end to end; a use case in Service decomposition's sense, so one trigger from one Client.

**Pulse**:
One step of the build order: increments with no `Depends on` between them, so they can run at once. Every pulse is a layer pulse except the last, the Behaviours pulse.
_Avoid_: phase, wave, sprint, stage, sub-pulse

**Layer pulse**:
A pulse that builds one part of the build order (Utilities and build infrastructure, Resources, ResourceAccess, Engines, Managers or Clients); each increment in it touches at most one service, and it closes with a pulse milestone. Utilities and Managers may take more than one, numbered from the second (`Managers 2`).

**Behaviours pulse**:
The last pulse: one vertical increment per behaviour the proving path doesn't carry, each touching no service; it has no pulse milestone, and the map is done when its rows are.
_Avoid_: acceptance pulse, release pulse

**Pulse milestone**:
The increment that closes a layer pulse with integration and regression across that pulse; it touches no service.
_Avoid_: gate, checkpoint, milestone

**Execution complexity**:
The complexity of a map's increment network: E − N + 2 over its live rows and their in-map `Depends on` edges, with a virtual start and end node; check 5 caps it at 12. For a pulsed map it is Σ(pulse width − 1) + 1.
_Avoid_: cyclomatic complexity

**Proving path**:
The increments, ordered by their dependencies, that carry one behaviour through a subsystem whose decomposition hasn't been exercised, built ahead of the pulses.
_Avoid_: spike, pilot
