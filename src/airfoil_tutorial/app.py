"""This is your app - the file you edit during the workshop.

The workshop guide attaches itself automatically (via metaclass=TutorialMeta),
so everything inside the class is yours to rewrite.
"""

from ngapp.app import App
from ngapp.components import *

from ngapp.tutorials.airfoil import TutorialMeta


class AirfoilChallenge(App):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.build_inputs()
        self.build_results()
        self.build_view()
        self.connect()
        self.build_layout()
        self.apply_style()

    def build_inputs(self):
        # four different input widgets - slider, dropdown, number field, knob
        self.camber = QSlider(ui_min=0, ui_max=9, ui_step=1, ui_model_value=2,
                              ui_label_always=True, ui_markers=True,
                              ui_style="margin-top: 30px;")
        self.camber_pos = QSelect(ui_label="Camber position (%)", ui_outlined=True,
                                  ui_options=[0, 10, 20, 30, 40, 50, 60, 70, 80, 90],
                                  ui_model_value=40)
        self.thickness = QInput(ui_label="Thickness (%)", ui_type="number",
                                ui_model_value=12, ui_outlined=True)
        self.angle = QKnob(ui_min=-5, ui_max=15, ui_step=1, ui_model_value=5,
                           ui_show_value=True, ui_size="90px",
                           ui_color="primary", ui_track_color="grey-3")
        self.input_panel = Col(
            Heading("Airfoil", 6),
            Label("Max camber (%)"), self.camber,
            self.camber_pos,
            self.thickness,
            Label("Angle of attack (°)"), Centered(self.angle),
            ui_style="width: 340px; height: 100%; padding: 24px; gap: 12px;",
        )

    def build_view(self):
        # reuse a component from another app: ngsolve_gui's pick-info card
        from ngsolve_gui.pick_overlay import PickOverlay
        self.webgpu = WebgpuComponent(id="viewport", width="100%", height="100%")
        self.pick_overlay = PickOverlay()
        # the card defaults to the bottom; pin it to the top-left of the canvas
        self.pick_overlay.ui_style = "top: 12px; right: 12px; left: auto; bottom: auto;"

    def connect(self):
        # redraw whenever an input changes, and draw once the canvas is mounted
        for w in (self.camber, self.thickness, self.angle):
            w.on_change(self.solve_and_draw)
        self.camber_pos.on_update_model_value(self.solve_and_draw)
        self.webgpu.on_mounted(self.solve_and_draw)

    def solve_and_draw(self, *args):
        import ngsolve_webgpu as nw
        from .utils import solve
        result = solve(self.camber.ui_model_value, self.camber_pos.ui_model_value,
                       self.thickness.ui_model_value, self.angle.ui_model_value)
        mesh_data = nw.MeshData(result.mesh)
        cmap = nw.Colormap(colormap="viridis")
        renderer = nw.CFRenderer(nw.FunctionData(mesh_data, result.speed, order=3),
                                 colormap=cmap)
        self.webgpu.draw([renderer, nw.Colorbar(cmap)])
        self.result_table.ui_rows = [
            {"q": "Lift  C_L", "v": f"{result.lift:.3f}"},
            {"q": "Drag  C_D", "v": f"{result.drag:.4f}"},
            {"q": "L / D",     "v": f"{result.ld:.1f}"},
        ]
        self.history.append(result.ld)
        self.plot.draw({
            "data": [{"x": list(range(1, len(self.history) + 1)), "y": self.history,
                      "type": "scatter", "mode": "lines+markers",
                      "line": {"color": "#1565C0"}}],
            "layout": {"margin": {"l": 44, "r": 14, "t": 52, "b": 36},
                       "title": {"text": "L/D over your attempts", "y": 0.92},
                       "xaxis": {"title": "attempt"}, "yaxis": {"title": "L/D"}},
        })
        self.setup_pick(renderer, result.mesh, result.speed)

    def build_layout(self):
        self.dark_mode = QToggle(ui_label="Dark", ui_icon="mdi-weather-night",
                                 ui_color="white", ui_model_value=False)
        toolbar = QToolbar(QToolbarTitle("Airfoil Challenge"), QSpace(),
                           self.dark_mode, ui_class="bg-primary text-white")
        self.component = Col(
            toolbar,
            Row(
                Div(self.input_panel,
                    ui_style="flex: 0 0 auto; height: 100%; overflow: auto;"),
                Div(self.webgpu, self.pick_overlay,
                    ui_style="flex: 1 1 0; min-width: 0; height: 100%;"
                             " overflow: hidden; position: relative;"),
                ui_class="no-wrap items-stretch col-grow",
                ui_style="min-height: 0;",
            ),
            ui_class="no-wrap",
            ui_style="width: 100%; height: 100vh; overflow: hidden;",
        )

    def build_results(self):
        # a lift/drag table + an L/D plot of every attempt, under the inputs
        self.history = []
        self.result_table = QTable(
            ui_columns=[{"name": "q", "label": "Quantity", "field": "q", "align": "left"},
                        {"name": "v", "label": "Value", "field": "v", "align": "right"}],
            ui_rows=[], ui_row_key="q", ui_dense=True, ui_flat=True,
            ui_bordered=True, ui_hide_pagination=True)
        self.plot = PlotlyComponent(id="ld_plot",
                                    ui_style="height: 230px; margin-top: 12px;")
        self.input_panel.ui_children = self.input_panel.ui_children + [
            QSeparator(ui_class="q-my-md"),
            Label("Results", ui_class="text-subtitle2"),
            self.result_table,
            self.plot,
        ]

    def apply_style(self):
        # adopt the ngsolve_gui theme + wire the dark toggle to a user setting
        try:
            from ngsolve_gui.cerbsim_style import install, set_theme
            install(self)

            # self.usersettings is a per-user, per-app key/value store that
            # persists to a small JSON file on disk - so choices survive an app
            # restart. Restore the saved theme (default light on first run).
            self.dark_mode.ui_model_value = self.usersettings.get(
                "dark_mode", default=False)

            def toggle(*args):
                dark = bool(self.dark_mode.ui_model_value)
                set_theme(self, "dark" if dark else "light")
                try:
                    self.dark_mode.quasar.dark.set(dark)
                except Exception:
                    pass
                # remember the choice for next time
                self.usersettings.set("dark_mode", dark)

            self.dark_mode.on_update_model_value(toggle)
            self.on_mounted(toggle)   # apply the restored theme on startup
        except Exception as exc:
            print("ngsolve_gui style not available:", exc)

        # your own color palette, then your own CSS class on the panel
        self.set_colors(primary="#0E7C86", secondary="#3AA8B0", accent="#FF8A3D",
                        dark="#1F2933", positive="#2E9E5B", negative="#E5484D",
                        info="#3AA8B0", warning="#F5A524")
        from ngapp.style import Style, StyleSheet
        self.style_sheet = StyleSheet(prefix="af")
        card = self.style_sheet.add(Style(
            background="var(--panel, #ffffff)",
            border_left="4px solid var(--accent, #FF8A3D)",
            border_right="1px solid var(--border, #e0e0e0)",
            box_shadow="2px 0 16px rgba(0, 0, 0, 0.12)"), name="af-panel")
        self.style_sheet.inject(self)
        self.input_panel.ui_class = str(card)

    def setup_pick(self, renderer, mesh, field):
        # hover picking: on_mousemove triggers a GPU pick at the cursor, the
        # result comes back through the renderer's on_select, and on_mouseout
        # hides the card when the pointer leaves the canvas.
        from ngsolve_webgpu.pick import MeshPickResult
        scene = self.webgpu.scene

        def on_select(event):
            try:
                r = MeshPickResult(event, mesh, scene.options, kind="surface")
                x, y, _ = r.world_pos
                self.pick_overlay.show_info("Flow", [
                    ("x", f"{x:.2f}"), ("y", f"{y:.2f}"),
                    ("speed", f"{r.evaluate(field, mesh):.3f}")], accent_last=True)
            except Exception:
                self.pick_overlay.hide()

        renderer.on_select(on_select)
        scene.input_handler.on_mousemove(
            lambda ev: scene.select(ev["canvasX"], ev["canvasY"])
            if ev.get("buttons", 0) == 0 else None)
        scene.input_handler.on_mouseout(lambda ev: self.pick_overlay.hide())
