from nicegui import ui


class QueryForm:

	def __init__(self, on_patch) -> None:
		self._question = ui.textarea("Intent").classes("w-full")
		self._question.on("keydown.ctrl.enter", on_patch)
		with ui.row().classes("items-center"):
			self._k = ui.number("k", value=5, precision=0).classes("w-20")
			ui.space()
			self._button = ui.button("Patch", on_click=on_patch)

	@property
	def question(self) -> str:
		return (self._question.value or "").strip()

	@property
	def k(self) -> int:
		return int(self._k.value or 5)

	def reset(self) -> None:
		self._question.value = ""

	def set_busy(self, busy: bool) -> None:
		self._button.set_enabled(not busy)
		if busy:
			self._button.props("loading")
		else:
			self._button.props(remove="loading")


class PatchView:

    def __init__(self) -> None:
        self._box = ui.column().classes("w-full")

    def clear(self) -> None:
        self._box.clear()

    def show(self, res: dict) -> None:
        self.clear()
        with self._box:
            # ui.badge(
			# 	f"{res['status'].upper()} in {len(res['attempts'])} attempt(s)",
            #     color="green" if ok else "red"
            # )
            print(res)
            # for i, a in enumerate(res["attempts"]):
            #     status = "success" if a.success else a.log or ""
            #     label = (f"attempt {i + 1} · {status}")
            #     with ui.expansion(label).classes("w-full"):
            #         ui.code(a.proposed_patch or "(no output)").classes("w-full")
