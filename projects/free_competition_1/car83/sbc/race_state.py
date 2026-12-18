"""Race decisions for the three-fork course. One instance per run."""


class RaceState:
    def __init__(self, preview=False, legacy_finish=True, external_recovery=False):
        self.external_recovery = external_recovery
        self.preview = preview
        self.legacy_finish = legacy_finish
        self.pending = None
        self.active = None
        self.recent = []
        self.clear_frames = self.finish_frames = 0
        self.wait_for_blank = False
        self.completed = 0
        self.halt = None
        self.loss_since = None
        self.good_frames = 0

    def choose(self, arrow, fork, line, finish, now, uncertain=False):
        # A camera-only inspection session must recover after moving the camera.
        # Terminal competition latches remain enabled by default for vehicle use.
        if self.preview or not self.legacy_finish:
            finish = False
        if self.halt:
            return self.halt
        self.finish_frames = self.finish_frames + 1 if finish else 0
        if self.finish_frames >= 2:
            self.halt = "finished"
        if finish or self.halt:
            return self.halt or "lost"

        if not self.preview and self.loss_since is not None and now - self.loss_since >= 10:
            self.halt = "expired"
            return self.halt
        if self.active is None:
            if arrow == "unknown":
                self.wait_for_blank = False
            self.recent = (self.recent + [arrow])[-5:]
            if (not self.wait_for_blank and arrow in ("left", "right")
                    and self.recent.count(arrow) >= 3
                    and not any(v not in (arrow, "unknown") for v in self.recent)):
                self.pending = arrow
        if not line:
            if self.loss_since is None:
                self.loss_since = now
            self.good_frames = self.clear_frames = 0
            return "lost"
        if self.loss_since is not None:
            self.good_frames += 1
            if not self.external_recovery and self.good_frames < 3:
                return "lost"
            self.loss_since = None

        if fork:
            self.clear_frames = 0
            self.active = self.active or self.pending
            return self.active or "undecided"
        if self.active:
            if uncertain:
                self.clear_frames=0
                return 'undecided'
            self.clear_frames += 1
            if self.external_recovery and self.clear_frames<=3:
                return self.active
            if self.clear_frames >= (7 if self.external_recovery else 4):
                self.completed += 1
                self.pending = self.active = None
                self.recent.clear()
                self.wait_for_blank = arrow != "unknown"
        return "follow"
