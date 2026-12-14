#!/usr/bin/env python3
# ==============================================================================
# 👑 FLOWORK OS — ORBITAL CYBER WINGS HUD ENGINE
# Architecture: Pure Optical Crystal Glass Sci-Fi Cockpit Wings
# Left Wing & Right Wing Manager with 1-App Single-Slot Invariant
# Co-authored-by: Flowork Architecture Board & Dr. Flow
# ==============================================================================

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")

from gi.repository import Gtk, Gdk, GLib, Pango, PangoCairo
import cairo
import math
import subprocess
import os
import sys
import signal
import time
import json
import socket
from datetime import datetime

# ── FXCalc Core Mathematical Engine & Embedded Wing Widget ──
try:
    from fxcalc.fxcalc import (
        calculate_full_analysis as fx_calculate_full,
        SUPPORTED_PAIRS as FX_PAIRS,
        ACCOUNT_CURRENCIES as FX_CURRENCIES,
        LEVERAGE_OPTIONS as FX_LEVERAGES,
    )
except ImportError:
    sys.path.insert(0, "/opt/floworkos/engine")
    from fxcalc.fxcalc import (
        calculate_full_analysis as fx_calculate_full,
        SUPPORTED_PAIRS as FX_PAIRS,
        ACCOUNT_CURRENCIES as FX_CURRENCIES,
        LEVERAGE_OPTIONS as FX_LEVERAGES,
    )

# ── Dynamic Runtime Paths ──
RUNTIME_DIR = os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}"
SOCK_PATH = os.path.join(RUNTIME_DIR, "flowork_cyber_wing.sock")
STATE_FILE = os.path.join(RUNTIME_DIR, "flowork_power_timer.json")

# ── Colors ──
C_VOID        = (0.035, 0.051, 0.086)      # Deep obsidian glass
C_SURFACE     = (0.055, 0.078, 0.125)      # Card surface
C_WELL        = (0.020, 0.030, 0.050)      # Recessed well
C_SPECULAR    = (1.000, 1.000, 1.000)      # White rim highlight
C_BORDER_BASE = (0.200, 0.350, 0.500)      # Base border

C_GREEN       = (0.000, 1.000, 0.400)      # Matrix Razor #00ff66
C_CYAN        = (0.000, 0.950, 1.000)      # Electric Cyan #00f2fe
C_AMBER       = (1.000, 0.700, 0.000)      # Solar Amber #ffb300 (Restart)
C_GOLD        = (1.000, 0.750, 0.000)      # Cyber Gold
C_RED         = (1.000, 0.200, 0.350)      # Neon Crimson #ff3359 (Shutdown)
C_PURPLE      = (0.650, 0.350, 1.000)      # Quantum Purple (Suspend)
C_TEXT_WHITE  = (0.940, 0.960, 0.980)      # Crisp white
C_TEXT_MUTED  = (0.500, 0.580, 0.680)      # Muted slate

FX_PAIRS_CONFIG = {
    "EUR/USD": {"base": "EUR", "quote": "USD", "spread": 0.8, "default_high": 1.0580, "default_low": 1.0510, "digits": 4, "step": 0.0005},
    "GBP/USD": {"base": "GBP", "quote": "USD", "spread": 1.2, "default_high": 1.2650, "default_low": 1.2580, "digits": 4, "step": 0.0005},
    "USD/JPY": {"base": "USD", "quote": "JPY", "spread": 1.0, "default_high": 154.80, "default_low": 153.90, "digits": 2, "step": 0.10},
    "XAU/USD": {"base": "XAU", "quote": "USD", "spread": 2.5, "default_high": 2695.0, "default_low": 2675.0, "digits": 1, "step": 2.0},
}

ACTIONS = [
    {
        "id": "reboot",
        "label": "RESTART",
        "icon": "⚡",
        "cmd": ["systemctl", "reboot"],
        "color": C_AMBER,
    },
    {
        "id": "poweroff",
        "label": "SHUTDOWN",
        "icon": "🛑",
        "cmd": ["systemctl", "poweroff"],
        "color": C_RED,
    },
    {
        "id": "suspend",
        "label": "SLEEP",
        "icon": "🌙",
        "cmd": ["systemctl", "suspend"],
        "color": C_CYAN,
    },
]

PRESETS = [
    {"label": "5m",  "seconds": 5 * 60},
    {"label": "15m", "seconds": 15 * 60},
    {"label": "30m", "seconds": 30 * 60},
    {"label": "45m", "seconds": 45 * 60},
    {"label": "1h",  "seconds": 60 * 60},
    {"label": "2h",  "seconds": 120 * 60},
]


def abort_timer():
    """Cancel active countdown and terminate daemon."""
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r") as f:
                st = json.load(f)
            dpid = st.get("daemon_pid")
            if dpid and dpid > 0:
                try:
                    os.kill(dpid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
        except Exception:
            pass
        try:
            os.remove(STATE_FILE)
        except Exception:
            pass

    try:
        subprocess.run(["shutdown", "-c"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass

    try:
        subprocess.run([
            "notify-send",
            "-u", "normal",
            "-a", "Flowork Power Engine",
            "-i", "system-shutdown-symbolic",
            "⏱️ Power Timer Aborted",
            "Scheduled countdown safely cancelled."
        ], check=False)
    except Exception:
        pass


def get_active_state():
    """Returns active state dict if valid timer is running."""
    if not os.path.exists(STATE_FILE):
        return None
    try:
        with open(STATE_FILE, "r") as f:
            st = json.load(f)
        target = st.get("target_timestamp", 0)
        remaining = target - time.time()
        if remaining > 0:
            return st
        else:
            try:
                os.remove(STATE_FILE)
            except Exception:
                pass
            return None
    except Exception:
        return None


# ==============================================================================
# CYBER WING WINDOW COMPONENT
# ==============================================================================
class CyberWingWindow(Gtk.Window):
    def __init__(self, side: str = "left"):
        super().__init__(title=f"Flowork Cyber Wing ({side.upper()})")
        self.side = side.lower()  # "left" or "right"

        self.set_decorated(False)
        self.set_resizable(False)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_type_hint(Gdk.WindowTypeHint.NORMAL)
        self.set_wmclass("flowork-cyber-wing", "Flowork-Cyber-Wing")
        self.set_role("flowork-cyber-wing")
        self.set_accept_focus(True)
        self.set_keep_above(False)
        self.set_keep_below(True)

        screen = self.get_screen()
        visual = screen.get_rgba_visual()
        if visual:
            self.set_visual(visual)
        self.set_app_paintable(True)

        # Active App in this Wing (Single-Slot Invariant!)
        self.active_app = None  # e.g. "timer", "system", etc.

        # Animation states (Slide & Bloom)
        self.is_open = False
        self.anim_progress = 0.0
        self.anim_id = None
        self.pulse_phase = 0.0

        # Timer App State
        self.timer_action = 0  # 0: reboot, 1: poweroff, 2: suspend
        self.timer_seconds = 15 * 60
        self.timer_counting = False
        self.timer_target = 0.0
        self.timer_active_total = 0
        self.timer_source_id = None

        # Canvas (Pure Sovereign Vector Engine)
        self.chassis_darea = Gtk.DrawingArea()
        self.chassis_darea.connect("draw", self.on_draw)
        self.chassis_darea.add_events(
            Gdk.EventMask.POINTER_MOTION_MASK
            | Gdk.EventMask.BUTTON_PRESS_MASK
            | Gdk.EventMask.LEAVE_NOTIFY_MASK
            | Gdk.EventMask.SCROLL_MASK
        )
        self.chassis_darea.connect("motion-notify-event", self.on_motion)
        self.chassis_darea.connect("button-press-event", self.on_click)
        self.chassis_darea.connect("leave-notify-event", self.on_leave)
        self.chassis_darea.connect("scroll-event", self.on_scroll)
        self.add(self.chassis_darea)

        # Dynamically calculate responsive geometry matching Forex, Crypto & Orbital Reactor
        self.update_geometry()
        screen.connect("size-changed", lambda *_: self.update_geometry())
        screen.connect("monitors-changed", lambda *_: self.update_geometry())

        # Hover & Hitbox Registry (Timer)
        self.hover_x = -1
        self.hover_y = -1
        self._close_hitbox = None
        self._action_hitboxes = []
        self._preset_hitboxes = []
        self._step_hitboxes = []
        self._initiate_hitbox = None
        self._bg_hitbox = None
        self._cancel_hitbox = None
        self._time_well_hitbox = None

        self.hovered_close = False
        self.hovered_action = -1
        self.hovered_preset = -1
        self.hovered_step = None
        self.hovered_initiate = False
        self.hovered_bg = False
        self.hovered_cancel = False

        # FXCalc State & Hitbox Registry (Native Sovereign Vector HUD)
        self.fx_currency = "USD"
        self.fx_leverage = "50:1"
        self.fx_pair = "EUR/USD"
        self.fx_margin = 10000.0
        self.fx_risk = 250.0
        self.fx_sl = 20.0
        self.fx_high = 1.0580
        self.fx_low = 1.0510
        self.fx_result = None

        self._fx_curr_hitboxes = []
        self._fx_lev_hitboxes = []
        self._fx_pair_hitboxes = []
        self._fx_step_hitboxes = []
        self._fx_preset_hitboxes = []
        self._fx_calc_btn_hitbox = None
        self._fx_risk_well_hitbox = None

        self.hovered_fx_curr = None
        self.hovered_fx_lev = None
        self.hovered_fx_pair = None
        self.hovered_fx_step = None
        self.hovered_fx_preset = None
        self.hovered_fx_calc = False

        self._recompute_fxcalc()

        self.add_events(Gdk.EventMask.KEY_PRESS_MASK)
        self.connect("key-press-event", self.on_key_press)
        self.connect("destroy", self.on_destroy)

        # Sync existing timer state if present
        self._sync_timer_state()
        self._start_pulse_ticker()

    def update_geometry(self):
        """
        Dynamically calculates responsive wing geometry:
        - TOP: Stops strictly below Forex Calendar line 3 (with safe gap)
        - BOTTOM: Stops strictly above Crypto Ticker line 1 (with safe gap)
        - WIDTH: Left wing matches Forex/Crypto left 4 columns; Right wing matches right 4 columns
        - NOTCH: Inward chevron apex stops precisely in front of central satellite nodes (4K RENDER / SUNO 59S)
        - RESPONSIVE: Fully recalculates on any monitor resolution (Ultrawide, FHD, Laptop, QHD, etc.)
        """
        screen = self.get_screen()
        sw = max(640, screen.get_width())
        sh = max(480, screen.get_height())

        # Exact scale formula matching reactor_hud.py & financial_orbit.py
        self.ui_scale = max(0.52, min(1.0, min(float(sw) / 1920.0, float(sh) / 1080.0)))
        scale = self.ui_scale

        cx = sw / 2.0
        cy = sh / 2.0

        gap_center = 142.0 * scale
        col_pitch = 158.0 * scale
        col_half_w = col_pitch / 2.0

        # Reactor HUD window geometry matching reactor_hud.py
        hud_h = min(816, max(400, sh - 140))
        hud_pos_y = max(132, int((sh - hud_h) // 2))

        # Vertical Safe Corridor: strictly between Forex bottom and Crypto top
        # Forex in reactor_hud: y_top = 92 * scale, line 3 is at y_top + 30 * scale, text height ~14 * scale
        forex_bottom_screen = hud_pos_y + (92.0 + 44.0) * scale
        crypto_top_screen = hud_pos_y + 705.0 * scale

        gap_v = 18.0 * scale
        self.dock_y = int(forex_bottom_screen + gap_v)
        bottom_y = int(crypto_top_screen - gap_v)
        self.win_h = max(300, bottom_y - self.dock_y)

        # Horizontal Safe Span: matching Forex & Crypto columns
        col_0_x = cx - gap_center - 3.0 * col_pitch
        col_3_x = cx - gap_center - 0.0 * col_pitch
        col_4_x = cx + gap_center + 0.0 * col_pitch
        col_7_x = cx + gap_center + 3.0 * col_pitch

        r_orbit = 222.0 * scale
        r_node = 44.0 * scale
        horn_clearance = 54.0 * scale
        notch_flange = 36.0 * scale

        # Outermost edges of Forex news columns
        col_0_outer = col_0_x - 44.0 * scale
        col_7_outer = col_7_x + 44.0 * scale

        if self.side == "left":
            # 4K RENDER equator node (180 deg) - Horns stay clear of circle
            left_node_outer = (cx - r_orbit) - r_node
            horn_screen_x = int(left_node_outer - horn_clearance)
            notch_apex_screen = horn_screen_x - notch_flange

            # Left boundary aligns flush with the outer edge ("akhir") of Forex news (Col 0)
            self.dock_x = int(col_0_outer)
            self.win_w = max(240, horn_screen_x - self.dock_x)

            # Inward notch apex indents smoothly
            self.notch_apex_x = notch_apex_screen - self.dock_x
            self.notch_depth = self.win_w - self.notch_apex_x

            self.content_x = 16.0 * scale
            self.content_w = max(200.0 * scale, self.notch_apex_x - self.content_x - 14.0 * scale)
        else:
            # SUNO 59S equator node (0 deg) - Horns stay clear of circle
            right_node_outer = (cx + r_orbit) + r_node
            horn_screen_x = int(right_node_outer + horn_clearance)
            notch_apex_screen = horn_screen_x + notch_flange

            # Right boundary aligns flush with outer edge ("akhir") of Forex news (Col 7)
            self.dock_x = horn_screen_x
            self.win_w = max(410, int(col_7_outer) - self.dock_x)

            # Inward notch apex indents smoothly
            self.notch_apex_x = notch_apex_screen - self.dock_x
            self.notch_depth = self.notch_apex_x

            self.content_x = self.notch_apex_x + 14.0 * scale
            self.content_w = max(340.0 * scale, (self.win_w - 16.0 * scale) - self.content_x)

        self.notch_half_h = 76.0 * scale
        self.reactor_local_y = cy - self.dock_y

        self.set_size_request(self.win_w, self.win_h)
        self.resize(self.win_w, self.win_h)
        self.move(self.dock_x, self.dock_y)
        self.queue_draw()

    def _convert_curr(self, amount: float, from_curr: str, to_curr: str) -> float:
        if from_curr == to_curr:
            return amount
        rates = {
            "USD": 1.0,
            "EUR": 1.0550,
            "GBP": 1.2620,
            "JPY": 1.0 / 154.50,
            "CHF": 1.0 / 0.8850,
            "AUD": 0.6520,
            "CAD": 1.0 / 1.4050,
            "NZD": 0.5890,
            "XAU": 2685.00,
        }
        usd_val = amount * rates.get(from_curr, 1.0)
        return usd_val / rates.get(to_curr, 1.0)

    def _recompute_fxcalc(self):
        try:
            cfg = FX_PAIRS_CONFIG.get(self.fx_pair, FX_PAIRS_CONFIG["EUR/USD"])
            quote_curr = cfg["quote"]
            base_curr = cfg["base"]
            spread_pips = cfg.get("spread", 1.0)

            # Accurate cross rate conversion to account (home) currency
            home_quote_rate = self._convert_curr(1.0, quote_curr, self.fx_currency)
            if home_quote_rate <= 0:
                home_quote_rate = 1.0

            # Effective SL distance including pair spread
            eff_sl = max(1.0, float(self.fx_sl) + spread_pips)

            analysis = fx_calculate_full(
                account_currency=self.fx_currency,
                available_margin=float(self.fx_margin),
                leverage_str=self.fx_leverage,
                instrument_name=self.fx_pair,
                risk_amount=float(self.fx_risk),
                stop_loss_pips=float(self.fx_sl),
                high_price=float(self.fx_high),
                low_price=float(self.fx_low),
                home_quote_rate=home_quote_rate
            )

            if analysis.get("error"):
                self.fx_result = {"error": analysis["error"]}
            else:
                avg_pv = analysis.get("avg_pip_value", 0.0)
                spread_cost = spread_pips * avg_pv
                self.fx_result = {
                    "pair": self.fx_pair,
                    "avg_lots": analysis.get("avg_lots", 0.0),
                    "avg_units": analysis.get("avg_units", 0),
                    "high_lots": analysis.get("high_lots", 0.0),
                    "high_units": analysis.get("high_units", 0),
                    "low_lots": analysis.get("low_lots", 0.0),
                    "low_units": analysis.get("low_units", 0),
                    "max_lots": analysis.get("max_lots", 0.0),
                    "max_units": analysis.get("max_units", 0),
                    "avg_pip_value": avg_pv,
                    "margin_used": analysis.get("margin_used", 0.0),
                    "wcma": analysis.get("wcma", 0.0),
                    "utilization": analysis.get("position_utilization", 0.0),
                    "spread_pips": spread_pips,
                    "spread_cost": spread_cost,
                    "eff_sl": eff_sl,
                    "error": "",
                }
        except Exception as e:
            self.fx_result = {"error": str(e)}

    def _sync_timer_state(self):
        st = get_active_state()
        if st:
            self.timer_counting = True
            self.timer_target = st.get("target_timestamp", 0)
            self.timer_active_total = st.get("total_seconds", 900)
            act_id = st.get("action", "reboot")
            for i, a in enumerate(ACTIONS):
                if a["id"] == act_id:
                    self.timer_action = i
                    break
            self._start_timer_ticker()

    def _start_pulse_ticker(self):
        def pulse_tick():
            self.pulse_phase = (self.pulse_phase + 0.05) % (2 * math.pi)
            if self.is_open and self.timer_counting:
                self.queue_draw()
            return True
        GLib.timeout_add(33, pulse_tick)

    def _start_timer_ticker(self):
        if self.timer_source_id:
            GLib.source_remove(self.timer_source_id)

        def tick():
            if not self.timer_counting:
                return False
            now = time.time()
            rem = self.timer_target - now
            if rem <= 0:
                self.timer_counting = False
                self.timer_source_id = None
                self.queue_draw()
                # Fire action immediately
                act = ACTIONS[self.timer_action]
                try:
                    subprocess.Popen(act["cmd"], start_new_session=True)
                except Exception:
                    subprocess.Popen(["sudo", "-n"] + act["cmd"], start_new_session=True)
                return False
            self.queue_draw()
            return True

        self.timer_source_id = GLib.timeout_add(100, tick)

    # ── Single-Slot App Switcher / Wing Control ──
    def open_app(self, app_name: str):
        """Open or swap app in this wing. Enforces 1-App Invariant."""
        app_name = app_name.lower().strip()

        # Mutual exclusion: Right Wing (FXCalc) vs Popamp
        if self.side == "right":
            try:
                subprocess.run(
                    ["bash", "-c", "xdotool search --class Popamp 2>/dev/null | while read -r wid; do xdotool windowminimize \"$wid\" 2>/dev/null; done"],
                    timeout=1,
                )
            except Exception:
                pass

        # Mutual exclusion: Left Wing (Timer) vs Trending bloom
        if self.side == "left":
            sock_hud = os.path.join(RUNTIME_DIR, "flowork_reactor_hud.sock")
            if os.path.exists(sock_hud):
                try:
                    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                    s.connect(sock_hud)
                    s.sendall(b"close trending")
                    s.close()
                except Exception:
                    pass

        self.active_app = app_name
        self.is_open = True
        try:
            with open(os.path.join(RUNTIME_DIR, "flowork_cyber_wing_active.flag"), "w") as f:
                f.write("1")
        except Exception:
            pass
        sock_hud = os.path.join(RUNTIME_DIR, "flowork_reactor_hud.sock")
        if os.path.exists(sock_hud):
            try:
                s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                s.connect(sock_hud)
                s.sendall(b"wing open")
                s.close()
            except Exception:
                pass
        self.show_all()
        self.set_keep_below(True)
        self._animate_wing(target=1.0)

    def close_wing(self):
        """Retract and hide this wing."""
        def on_closed():
            self.hide()
            self.is_open = False
            flag = os.path.join(RUNTIME_DIR, "flowork_cyber_wing_active.flag")
            if os.path.exists(flag):
                try:
                    os.remove(flag)
                except Exception:
                    pass
            sock_hud = os.path.join(RUNTIME_DIR, "flowork_reactor_hud.sock")
            if os.path.exists(sock_hud):
                try:
                    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                    s.connect(sock_hud)
                    s.sendall(b"wing close")
                    s.close()
                except Exception:
                    pass
        self.is_open = False
        self._animate_wing(target=0.0, on_done=on_closed)

    def toggle_app(self, app_name: str):
        """Toggle app: If already open with same app -> close. If different -> swap."""
        app_name = app_name.lower().strip()
        if self.is_open and self.active_app == app_name:
            self.close_wing()
        else:
            self.open_app(app_name)

    def _animate_wing(self, target: float, on_done=None):
        if self.anim_id:
            GLib.source_remove(self.anim_id)

        step = 0.042 if target > self.anim_progress else -0.065

        def tick():
            self.anim_progress += step
            if (step > 0 and self.anim_progress >= target) or (step < 0 and self.anim_progress <= target):
                self.anim_progress = target
                self.anim_id = None
                if target == 0.0:
                    self.is_open = False
                    self.active_app = None
                if on_done:
                    on_done()
                self.queue_draw()
                return False
            self.queue_draw()
            return True

        self.anim_id = GLib.timeout_add(16, tick)

    def _ease_out(self, t):
        return 1.0 - (1.0 - t) ** 3

    # ==========================================================================
    # CAIRO RENDERING: STAGGERED FLOATING CYBERPUNK HUD (ZERO CHASSIS BACKGROUND)
    # ==========================================================================
    def on_draw(self, _widget, cr):
        if self.anim_progress <= 0.001:
            return True

        w, h = self.win_w, self.win_h

        # Clear canvas — completely 100% transparent!
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)

        # ── STAGGERED 3-TIER REVEAL CHOREOGRAPHY (No rigid bounding chassis) ──
        t = self.anim_progress

        # Tier 1: Action Selector Tabs (Restart, Shutdown, Sleep) + Header
        t1 = max(0.0, min(1.0, (t - 0.00) / 0.50))
        p1 = self._ease_out(t1)
        slide1 = (1.0 - p1) * (36.0 if self.side == "left" else -36.0)

        # Tier 2: Kolom Kotak (Duration Presets + Recessed Digital Clock Well / Countdown Gauge)
        t2 = max(0.0, min(1.0, (t - 0.22) / 0.55))
        p2 = self._ease_out(t2)
        slide2 = (1.0 - p2) * (36.0 if self.side == "left" else -36.0)

        # Tier 3: Baru Buton (Initiate Button / Dual Action Buttons)
        t3 = max(0.0, min(1.0, (t - 0.50) / 0.50))
        p3 = self._ease_out(t3)
        slide3 = (1.0 - p3) * (36.0 if self.side == "left" else -36.0)

        pctx = PangoCairo.create_context(cr)
        layout = Pango.Layout.new(pctx)

        # ── Render Active App Content inside Wing ──
        if self.active_app == "timer":
            self._draw_timer_content(cr, layout, w, h, p1, p2, p3, slide1, slide2, slide3)
        elif self.active_app == "fxcalc":
            self._draw_fxcalc_content(cr, layout, w, h, p1, p2, p3, slide1, slide2, slide3)
        else:
            self._draw_placeholder_content(cr, layout, w, h, self._ease_out(t))

        return True

    def _build_wing_path(self, cr, w, h):
        """Constructs the angular cyberpunk wing with inward chevron notch matching user sketch."""
        scale = getattr(self, "ui_scale", 1.0)
        pad = 8.0 * scale
        r = 16.0 * scale

        x0, y0 = pad, pad
        x1, y1 = w - pad, h - pad
        mid_y = getattr(self, "reactor_local_y", (y0 + y1) / 2.0)
        notch_apex = getattr(self, "notch_apex_x", (w - 60.0 if self.side == "left" else 60.0))
        notch_half_h = getattr(self, "notch_half_h", 76.0 * scale)

        cr.new_path()
        if self.side == "left":
            # Left wing: Notch is on the RIGHT side (facing the center reactor node)
            cr.move_to(x0 + r, y0)
            cr.line_to(x1 - r, y0)
            cr.arc(x1 - r, y0 + r, r, -math.pi / 2, 0)
            # Upper right horn edge down to notch
            cr.line_to(x1, mid_y - notch_half_h)
            # Inward notch (indentation towards left towards apex)
            cr.line_to(notch_apex, mid_y)
            # Notch recovery outward towards lower horn
            cr.line_to(x1, mid_y + notch_half_h)
            # Lower right horn edge down
            cr.line_to(x1, y1 - r)
            cr.arc(x1 - r, y1 - r, r, 0, math.pi / 2)
            # Bottom edge to left
            cr.line_to(x0 + r, y1)
            cr.arc(x0 + r, y1 - r, r, math.pi / 2, math.pi)
            # Straight left outer edge
            cr.line_to(x0, y0 + r)
            cr.arc(x0 + r, y0 + r, r, math.pi, 3 * math.pi / 2)
        else:
            # Right wing: Notch is on the LEFT side (facing center reactor node)
            cr.move_to(x0 + r, y0)
            cr.line_to(x1 - r, y0)
            cr.arc(x1 - r, y0 + r, r, -math.pi / 2, 0)
            # Right outer edge straight down
            cr.line_to(x1, y1 - r)
            cr.arc(x1 - r, y1 - r, r, 0, math.pi / 2)
            # Bottom edge to left
            cr.line_to(x0 + r, y1)
            cr.arc(x0 + r, y1 - r, r, math.pi / 2, math.pi)
            # Lower left horn edge up to notch
            cr.line_to(x0, mid_y + notch_half_h)
            # Inward notch (indentation towards right towards apex)
            cr.line_to(notch_apex, mid_y)
            # Notch recovery outward towards upper horn
            cr.line_to(x0, mid_y - notch_half_h)
            # Upper left horn edge up
            cr.line_to(x0, y0 + r)
            cr.arc(x0 + r, y0 + r, r, math.pi, 3 * math.pi / 2)

        cr.close_path()

    def _draw_horn_telemetry(self, cr, layout, w, h, p):
        pad = 8.0
        cr.save()
        if self.side == "left":
            horn_x0 = getattr(self, "notch_apex_x", w - 180.0) + 14.0
            horn_x1 = w - pad - 12.0
            if horn_x1 > horn_x0 + 20:
                cr.set_source_rgba(C_CYAN[0], C_CYAN[1], C_CYAN[2], 0.22 * p)
                cr.set_line_width(1.0)
                for lx in range(int(horn_x0), int(horn_x1), 16):
                    cr.move_to(lx, 16)
                    cr.line_to(lx + 8, 30)
                cr.stroke()

                layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 6.8"))
                layout.set_text("ORBITAL FLANK // L-01", -1)
                cr.set_source_rgba(C_CYAN[0], C_CYAN[1], C_CYAN[2], 0.60 * p)
                cr.move_to(horn_x0 + 4, 38)
                PangoCairo.show_layout(cr, layout)

                cr.set_source_rgba(C_GREEN[0], C_GREEN[1], C_GREEN[2], 0.22 * p)
                cr.set_line_width(1.0)
                for lx in range(int(horn_x0), int(horn_x1), 16):
                    cr.move_to(lx, h - 30)
                    cr.line_to(lx + 8, h - 16)
                cr.stroke()

                layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 6.8"))
                layout.set_text("SYS SYNC // LOCKED", -1)
                cr.set_source_rgba(C_GREEN[0], C_GREEN[1], C_GREEN[2], 0.60 * p)
                cr.move_to(horn_x0 + 4, h - 46)
                PangoCairo.show_layout(cr, layout)
        else:
            horn_x0 = pad + 12.0
            horn_x1 = getattr(self, "notch_apex_x", 180.0) - 14.0
            if horn_x1 > horn_x0 + 20:
                cr.set_source_rgba(C_CYAN[0], C_CYAN[1], C_CYAN[2], 0.22 * p)
                cr.set_line_width(1.0)
                for lx in range(int(horn_x0), int(horn_x1), 16):
                    cr.move_to(lx, 16)
                    cr.line_to(lx - 8, 30)
                cr.stroke()

                layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 6.8"))
                layout.set_text("ORBITAL FLANK // R-02", -1)
                cr.set_source_rgba(C_CYAN[0], C_CYAN[1], C_CYAN[2], 0.60 * p)
                cr.move_to(horn_x0 + 4, 38)
                PangoCairo.show_layout(cr, layout)

                cr.set_source_rgba(C_GREEN[0], C_GREEN[1], C_GREEN[2], 0.22 * p)
                cr.set_line_width(1.0)
                for lx in range(int(horn_x0), int(horn_x1), 16):
                    cr.move_to(lx, h - 30)
                    cr.line_to(lx - 8, h - 16)
                cr.stroke()

                layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 6.8"))
                layout.set_text("SYS SYNC // LOCKED", -1)
                cr.set_source_rgba(C_GREEN[0], C_GREEN[1], C_GREEN[2], 0.60 * p)
                cr.move_to(horn_x0 + 4, h - 46)
                PangoCairo.show_layout(cr, layout)
        cr.restore()

    # ==========================================================================
    # TIMER CONTENT INSIDE WING (STAGGERED 3-TIER REVEAL)
    # ==========================================================================
    def _draw_timer_content(self, cr, layout, w, h, p1, p2, p3, slide1, slide2, slide3):
        cx = getattr(self, "content_x", 24.0)
        cw = getattr(self, "content_w", w - 48.0)
        avail_w = cw

        # ── TIER 1: ACTION SELECTOR BUTTONS [RESTART] [SHUTDOWN] [SLEEP] (SOLID) ──
        if p1 > 0.001:
            cr.save()
            cr.translate(slide1, 0)
            tab_y = 66
            tab_h = 36
            gap = 6
            tab_w = (avail_w - (len(ACTIONS) - 1) * gap) / len(ACTIONS)
            self._action_hitboxes = []

            for i, act in enumerate(ACTIONS):
                tx = cx + i * (tab_w + gap)
                is_sel = (i == self.timer_action)
                is_hov = (i == self.hovered_action)
                col = act["color"]

                cr.new_path()
                self._rounded_rect(cr, tx, tab_y, tab_w, tab_h, 8)
                if is_sel:
                    # Solid Vibrant Accent Button (100% Solid Opaque)
                    cr.set_source_rgba(col[0], col[1], col[2], 1.0 * p1)
                    cr.fill_preserve()
                    cr.set_source_rgba(1.0, 1.0, 1.0, 0.40 * p1)
                    cr.set_line_width(1.2)
                    cr.stroke()
                elif is_hov:
                    # Solid Hover Surface
                    cr.set_source_rgba(0.12, 0.18, 0.28, 1.0 * p1)
                    cr.fill_preserve()
                    cr.set_source_rgba(col[0], col[1], col[2], 1.0 * p1)
                    cr.set_line_width(1.2)
                    cr.stroke()
                else:
                    # Solid Default Surface
                    cr.set_source_rgba(0.06, 0.10, 0.16, 1.0 * p1)
                    cr.fill_preserve()
                    cr.set_source_rgba(0.18, 0.26, 0.38, 1.0 * p1)
                    cr.set_line_width(1.0)
                    cr.stroke()

                layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 9"))
                layout.set_text(f"{act['icon']} {act['label']}", -1)
                tw, th = layout.get_pixel_size()
                if is_sel:
                    # Solid deep black text for high-contrast tactile solid button
                    cr.set_source_rgba(0.02, 0.04, 0.08, 1.0 * p1)
                elif is_hov:
                    cr.set_source_rgba(1.0, 1.0, 1.0, 1.0 * p1)
                else:
                    cr.set_source_rgba(0.72, 0.82, 0.92, 1.0 * p1)
                cr.move_to(tx + (tab_w - tw) / 2, tab_y + (tab_h - th) / 2)
                PangoCairo.show_layout(cr, layout)

                self._action_hitboxes.append((tx + slide1, tab_y, tab_w, tab_h))
            cr.restore()
        else:
            self._action_hitboxes = []

        # ── TIER 2 & TIER 3: DISPATCH SETUP OR COUNTDOWN ──
        if self.timer_counting:
            self._draw_timer_countdown(cr, layout, w, h, p2, p3, slide2, slide3)
        else:
            self._draw_timer_setup(cr, layout, w, h, p2, p3, slide2, slide3)

    def _draw_timer_setup(self, cr, layout, w, h, p2, p3, slide2, slide3):
        cx = getattr(self, "content_x", 24.0)
        cw = getattr(self, "content_w", w - 48.0)
        avail_w = cw
        act_col = ACTIONS[self.timer_action]["color"]

        # ── TIER 2: KOLOM KOTAK (Presets & Recessed Digital Clock Well) ──
        if p2 > 0.001:
            cr.save()
            cr.translate(slide2, 0)

            # Presets row
            pre_label_y = 114
            layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 8"))
            layout.set_text("DURATION PRESET", -1)
            cr.set_source_rgba(C_TEXT_MUTED[0], C_TEXT_MUTED[1], C_TEXT_MUTED[2], 0.75 * p2)
            cr.move_to(cx + 2, pre_label_y)
            PangoCairo.show_layout(cr, layout)

            pre_y = 130
            pre_h = 30
            pre_gap = 6
            cols = len(PRESETS)
            pre_w = (avail_w - (cols - 1) * pre_gap) / cols
            self._preset_hitboxes = []

            for i, pre in enumerate(PRESETS):
                px = cx + i * (pre_w + pre_gap)
                is_sel = (self.timer_seconds == pre["seconds"])
                is_hov = (i == self.hovered_preset)

                cr.new_path()
                self._rounded_rect(cr, px, pre_y, pre_w, pre_h, 7)
                if is_sel:
                    # Solid Vibrant Cyan Preset (100% Solid Opaque)
                    cr.set_source_rgba(C_CYAN[0], C_CYAN[1], C_CYAN[2], 1.0 * p2)
                    cr.fill_preserve()
                    cr.set_source_rgba(1.0, 1.0, 1.0, 0.40 * p2)
                    cr.set_line_width(1.2)
                    cr.stroke()
                elif is_hov:
                    cr.set_source_rgba(0.12, 0.20, 0.30, 1.0 * p2)
                    cr.fill_preserve()
                    cr.set_source_rgba(C_CYAN[0], C_CYAN[1], C_CYAN[2], 1.0 * p2)
                    cr.set_line_width(1.2)
                    cr.stroke()
                else:
                    cr.set_source_rgba(0.06, 0.10, 0.16, 1.0 * p2)
                    cr.fill_preserve()
                    cr.set_source_rgba(0.16, 0.24, 0.35, 1.0 * p2)
                    cr.set_line_width(1.0)
                    cr.stroke()

                layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 8.5"))
                layout.set_text(pre["label"], -1)
                tw, th = layout.get_pixel_size()
                if is_sel:
                    # Solid deep black text on solid cyan
                    cr.set_source_rgba(0.02, 0.04, 0.08, 1.0 * p2)
                elif is_hov:
                    cr.set_source_rgba(1.0, 1.0, 1.0, 1.0 * p2)
                else:
                    cr.set_source_rgba(0.70, 0.80, 0.90, 1.0 * p2)
                cr.move_to(px + (pre_w - tw) / 2, pre_y + (pre_h - th) / 2)
                PangoCairo.show_layout(cr, layout)

                self._preset_hitboxes.append((px + slide2, pre_y, pre_w, pre_h))

            # Recessed Digital Well (Solid Opaque Dark Obsidian)
            well_y = 172
            well_h = 136
            well_w = avail_w
            well_x = cx
            self._time_well_hitbox = (well_x + slide2, well_y, well_w, well_h)

            cr.new_path()
            self._rounded_rect(cr, well_x, well_y, well_w, well_h, 14)
            cr.set_source_rgba(0.04, 0.07, 0.12, 1.0 * p2)
            cr.fill_preserve()
            cr.set_source_rgba(act_col[0], act_col[1], act_col[2], 0.85 * p2)
            cr.set_line_width(1.5)
            cr.stroke()

            # Step Adjustment Buttons Layout
            self._step_hitboxes = []
            step_btn_w = 34
            step_btn_h = 28
            step_y_top = well_y + 24
            step_y_bot = well_y + 70

            left_steps = [
                ("-10m", -600, well_x + 10, step_y_top),
                ("-1m",  -60,  well_x + 10, step_y_bot),
            ]
            right_steps = [
                ("+1m",  +60,  well_x + well_w - 10 - step_btn_w, step_y_top),
                ("+5m",  +300, well_x + well_w - 10 - step_btn_w, step_y_bot),
            ]

            for s in left_steps:
                lbl, delta, sx, sy = s
                self._draw_step_btn(cr, layout, lbl, delta, sx, sy, step_btn_w, step_btn_h, p2, slide2)

            for s in right_steps:
                lbl, delta, sx, sy = s
                self._draw_step_btn(cr, layout, lbl, delta, sx, sy, step_btn_w, step_btn_h, p2, slide2)

            # Center Digital Clock (Solid Pure White, Zero Blurry Shadow)
            hours = self.timer_seconds // 3600
            mins = (self.timer_seconds % 3600) // 60
            secs = self.timer_seconds % 60

            layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 24"))
            time_str = f"{hours:02d}:{mins:02d}:{secs:02d}"
            layout.set_text(time_str, -1)
            tw, th = layout.get_pixel_size()

            clock_cx = well_x + well_w / 2

            cr.set_source_rgba(1.0, 1.0, 1.0, 1.0 * p2)
            cr.move_to(clock_cx - tw / 2, well_y + 42 - th / 2)
            PangoCairo.show_layout(cr, layout)

            # Sub-labels
            layout.set_font_description(Pango.FontDescription("JetBrains Mono 7.5"))
            layout.set_text("HRS       MINS       SECS", -1)
            sw, _ = layout.get_pixel_size()
            cr.set_source_rgba(0.55, 0.65, 0.75, 1.0 * p2)
            cr.move_to(clock_cx - sw / 2, well_y + 72)
            PangoCairo.show_layout(cr, layout)

            # Scroll hint
            layout.set_font_description(Pango.FontDescription("JetBrains Mono 7"))
            layout.set_text("▲ SCROLL MOUSE WHEEL ▲", -1)
            hw, _ = layout.get_pixel_size()
            cr.set_source_rgba(C_CYAN[0], C_CYAN[1], C_CYAN[2], 0.85 * p2)
            cr.move_to(clock_cx - hw / 2, well_y + well_h - 18)
            PangoCairo.show_layout(cr, layout)

            # Target Timestamp info
            target_dt = datetime.fromtimestamp(time.time() + self.timer_seconds)
            time_fmt = target_dt.strftime("%H:%M:%S")

            layout.set_font_description(Pango.FontDescription("JetBrains Mono 9"))
            act_info = ACTIONS[self.timer_action]
            txt = f"⚡ {act_info['label']} armed for {time_fmt} ({self.timer_seconds // 60}m)"
            layout.set_text(txt, -1)
            tw, _ = layout.get_pixel_size()
            cr.set_source_rgba(act_col[0], act_col[1], act_col[2], 1.0 * p2)
            cr.move_to(clock_cx - tw / 2, well_y + well_h + 16)
            PangoCairo.show_layout(cr, layout)

            cr.restore()
        else:
            self._preset_hitboxes = []
            self._time_well_hitbox = None
            self._step_hitboxes = []

        # ── TIER 3: BARU BUTON (Solid Vibrant Initiate Countdown Button) ──
        if p3 > 0.001:
            cr.save()
            cr.translate(slide3, 0)

            act_info = ACTIONS[self.timer_action]
            clock_cx = cx + avail_w / 2
            well_y = 172
            well_h = 136

            btn_y = well_y + well_h + 46
            btn_w = min(260.0 * getattr(self, "ui_scale", 1.0), avail_w - 20)
            btn_h = 46
            btn_x = cx + (avail_w - btn_w) / 2
            self._initiate_hitbox = (btn_x + slide3, btn_y, btn_w, btn_h)

            cr.new_path()
            self._rounded_rect(cr, btn_x, btn_y, btn_w, btn_h, 12)
            if self.hovered_initiate:
                # Solid Vibrant Hovered State
                cr.set_source_rgba(min(1.0, act_col[0] * 1.15), min(1.0, act_col[1] * 1.15), min(1.0, act_col[2] * 1.15), 1.0 * p3)
                cr.fill_preserve()
                cr.set_source_rgba(1.0, 1.0, 1.0, 0.70 * p3)
                cr.set_line_width(1.6)
                cr.stroke()
            else:
                # Solid Vibrant Normal State (100% Solid Opaque)
                cr.set_source_rgba(act_col[0], act_col[1], act_col[2], 1.0 * p3)
                cr.fill_preserve()
                cr.set_source_rgba(1.0, 1.0, 1.0, 0.35 * p3)
                cr.set_line_width(1.2)
                cr.stroke()

            layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 10.5"))
            btn_txt = f"INITIATE {act_info['label']} TIMER"
            layout.set_text(btn_txt, -1)
            tw, th = layout.get_pixel_size()
            # Solid deep black text for high-contrast tactile solid button
            cr.set_source_rgba(0.02, 0.04, 0.08, 1.0 * p3)
            cr.move_to(btn_x + (btn_w - tw) / 2, btn_y + (btn_h - th) / 2)
            PangoCairo.show_layout(cr, layout)

            cr.restore()
        else:
            self._initiate_hitbox = None

    def _draw_step_btn(self, cr, layout, label, delta, x, y, w, h, p, slide=0.0):
        is_hov = (self.hovered_step == label)
        cr.new_path()
        self._rounded_rect(cr, x, y, w, h, 7)
        if is_hov:
            cr.set_source_rgba(C_CYAN[0], C_CYAN[1], C_CYAN[2], 1.0 * p)
            cr.fill_preserve()
            cr.set_source_rgba(1.0, 1.0, 1.0, 0.50 * p)
            cr.set_line_width(1.2)
            cr.stroke()
            text_col = (0.02, 0.04, 0.08, 1.0 * p)
        else:
            cr.set_source_rgba(0.08, 0.13, 0.20, 1.0 * p)
            cr.fill_preserve()
            cr.set_source_rgba(0.20, 0.30, 0.42, 1.0 * p)
            cr.set_line_width(1.0)
            cr.stroke()
            text_col = (0.80, 0.88, 0.96, 1.0 * p)

        layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 8.5"))
        layout.set_text(label, -1)
        tw, th = layout.get_pixel_size()
        cr.set_source_rgba(text_col[0], text_col[1], text_col[2], text_col[3])
        cr.move_to(x + (w - tw) / 2, y + (h - th) / 2)
        PangoCairo.show_layout(cr, layout)

        self._step_hitboxes.append((label, delta, x + slide, y, w, h))

    def _draw_timer_countdown(self, cr, layout, w, h, p2, p3, slide2, slide3):
        act_info = ACTIONS[self.timer_action]
        act_col = act_info["color"]

        now = time.time()
        remaining = max(0.0, self.timer_target - now)
        total = max(1.0, float(self.timer_active_total))
        frac = min(1.0, max(0.0, remaining / total))
        is_imminent = (remaining <= 60.0)

        cx = getattr(self, "content_x", 24.0)
        cw = getattr(self, "content_w", w - 48.0)

        # ── TIER 2: CIRCULAR REACTOR GAUGE & COUNTDOWN TIME ──
        if p2 > 0.001:
            cr.save()
            cr.translate(slide2, 0)

            rcx, rcy = cx + cw / 2, 220
            rr = 70.0 * getattr(self, "ui_scale", 1.0)
            ring_w = 7.0

            cr.new_path()
            cr.set_line_width(ring_w)
            cr.set_source_rgba(0.12, 0.16, 0.22, 0.60 * p2)
            cr.arc(rcx, rcy, rr, 0, 2 * math.pi)
            cr.stroke()

            pulse_alpha = 0.70 + 0.25 * math.sin(self.pulse_phase * (3.0 if is_imminent else 1.0))
            cr.new_path()
            start_angle = -math.pi / 2
            end_angle = start_angle + (2 * math.pi * frac)
            cr.set_line_width(ring_w)
            cr.set_source_rgba(act_col[0], act_col[1], act_col[2], pulse_alpha * p2)
            cr.arc(rcx, rcy, rr, start_angle, end_angle)
            cr.stroke()

            # Digital Countdown Text inside Ring
            rem_int = int(remaining)
            chrs = rem_int // 3600
            cmins = (rem_int % 3600) // 60
            csecs = rem_int % 60

            if chrs > 0:
                c_str = f"{chrs:02d}:{cmins:02d}:{csecs:02d}"
                font_size = "24"
            else:
                c_str = f"{cmins:02d}:{csecs:02d}"
                font_size = "32"

            layout.set_font_description(Pango.FontDescription(f"JetBrains Mono Bold {font_size}"))
            layout.set_text(c_str, -1)
            tw, th = layout.get_pixel_size()

            cr.set_source_rgba(C_TEXT_WHITE[0], C_TEXT_WHITE[1], C_TEXT_WHITE[2], 0.98 * p2)
            cr.move_to(rcx - tw / 2, rcy - th / 2 - 4)
            PangoCairo.show_layout(cr, layout)

            # Status badge below time
            layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 8"))
            if is_imminent:
                layout.set_text("CRITICAL: IMMINENT", -1)
                cr.set_source_rgba(C_RED[0], C_RED[1], C_RED[2], 0.95 * p2)
            else:
                layout.set_text(f"{act_info['label']} ARMED", -1)
                cr.set_source_rgba(act_col[0], act_col[1], act_col[2], 0.90 * p2)
            stw, _ = layout.get_pixel_size()
            cr.move_to(rcx - stw / 2, rcy + th / 2 - 2)
            PangoCairo.show_layout(cr, layout)

            # Target info line
            target_dt = datetime.fromtimestamp(self.timer_target)
            t_fmt = target_dt.strftime("%H:%M:%S WIB")
            layout.set_font_description(Pango.FontDescription("JetBrains Mono 9"))
            status_line = f"Target Execution: {t_fmt} ({rem_int}s left)"
            layout.set_text(status_line, -1)
            itw, _ = layout.get_pixel_size()
            cr.set_source_rgba(C_TEXT_WHITE[0], C_TEXT_WHITE[1], C_TEXT_WHITE[2], 0.80 * p2)
            cr.move_to(rcx - itw / 2, 335)
            PangoCairo.show_layout(cr, layout)

            cr.restore()

        # ── TIER 3: BARU BUTON (Dual Solid Action Buttons [RETRACT] & [ABORT]) ──
        if p3 > 0.001:
            cr.save()
            cr.translate(slide3, 0)

            btn_y = 380
            gap = 12
            avail_w = cw
            btn_w = (avail_w - gap) / 2
            btn_h = 44

            # 1. RETRACT WING Button (Solid)
            bg_x = cx
            self._bg_hitbox = (bg_x + slide3, btn_y, btn_w, btn_h)

            cr.new_path()
            self._rounded_rect(cr, bg_x, btn_y, btn_w, btn_h, 12)
            if self.hovered_bg:
                cr.set_source_rgba(C_CYAN[0], C_CYAN[1], C_CYAN[2], 1.0 * p3)
                cr.fill_preserve()
                cr.set_source_rgba(1.0, 1.0, 1.0, 0.50 * p3)
                cr.set_line_width(1.5)
                cr.stroke()
                text_col = (0.02, 0.04, 0.08, 1.0 * p3)
            else:
                cr.set_source_rgba(0.08, 0.13, 0.20, 1.0 * p3)
                cr.fill_preserve()
                cr.set_source_rgba(0.22, 0.32, 0.45, 1.0 * p3)
                cr.set_line_width(1.0)
                cr.stroke()
                text_col = (0.85, 0.92, 1.0, 1.0 * p3)

            layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 9"))
            layout.set_text("RETRACT WING", -1)
            tw, th = layout.get_pixel_size()
            cr.set_source_rgba(text_col[0], text_col[1], text_col[2], text_col[3])
            cr.move_to(bg_x + (btn_w - tw) / 2, btn_y + (btn_h - th) / 2)
            PangoCairo.show_layout(cr, layout)

            # 2. ABORT TIMER Button (Solid Vibrant Red)
            abort_x = cx + btn_w + gap
            self._cancel_hitbox = (abort_x + slide3, btn_y, btn_w, btn_h)

            cr.new_path()
            self._rounded_rect(cr, abort_x, btn_y, btn_w, btn_h, 12)
            if self.hovered_cancel:
                cr.set_source_rgba(1.0, 0.35, 0.48, 1.0 * p3)
                cr.fill_preserve()
                cr.set_source_rgba(1.0, 1.0, 1.0, 0.60 * p3)
                cr.set_line_width(1.6)
                cr.stroke()
            else:
                cr.set_source_rgba(C_RED[0], C_RED[1], C_RED[2], 1.0 * p3)
                cr.fill_preserve()
                cr.set_source_rgba(1.0, 1.0, 1.0, 0.30 * p3)
                cr.set_line_width(1.2)
                cr.stroke()

            layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 9"))
            layout.set_text("ABORT TIMER", -1)
            tw, th = layout.get_pixel_size()
            cr.set_source_rgba(0.02, 0.04, 0.08, 1.0 * p3)
            cr.move_to(abort_x + (btn_w - tw) / 2, btn_y + (btn_h - th) / 2)
            PangoCairo.show_layout(cr, layout)

            cr.restore()
        else:
            self._bg_hitbox = None
            self._cancel_hitbox = None

    def _draw_placeholder_content(self, cr, layout, w, h, p):
        cx = getattr(self, "content_x", 24.0)
        cw = getattr(self, "content_w", w - 48.0)
        layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 12"))
        layout.set_text(f"{self.active_app.upper()} MODULE LOADED", -1)
        tw, th = layout.get_pixel_size()
        cr.set_source_rgba(C_CYAN[0], C_CYAN[1], C_CYAN[2], 0.85 * p)
        cr.move_to(cx + (cw - tw) / 2, 200)
        PangoCairo.show_layout(cr, layout)

    # ==========================================================================
    # FX CALCULATOR CONTENT (STAGGERED 3-TIER REVEAL, ZERO CHASSIS BACKGROUND)
    # ==========================================================================
    def _draw_fxcalc_content(self, cr, layout, w, h, p1, p2, p3, slide1, slide2, slide3):
        scale = getattr(self, "ui_scale", 1.0)
        cx = getattr(self, "content_x", 50.0)
        cw = getattr(self, "content_w", w - 60.0)
        avail_w = cw

        if self.fx_result is None:
            self._recompute_fxcalc()

        curr_sym = "$" if self.fx_currency == "USD" else ("€" if self.fx_currency == "EUR" else ("£" if self.fx_currency == "GBP" else "¥"))
        cfg = FX_PAIRS_CONFIG.get(self.fx_pair, FX_PAIRS_CONFIG["EUR/USD"])
        digits = cfg.get("digits", 4)
        spread_pips = cfg.get("spread", 1.0)

        # ── TIER 1: ACCOUNT CONFIGURATION [CURRENCY & LEVERAGE] (SOLID) ──
        if p1 > 0.001:
            cr.save()
            cr.translate(slide1, 0)
            self._fx_curr_hitboxes = []
            self._fx_lev_hitboxes = []

            # 1. Currency Selector
            curr_lbl_y = 28
            layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 7.5"))
            layout.set_text("ACCOUNT CURRENCY", -1)
            cr.set_source_rgba(0.58, 0.64, 0.72, 0.85 * p1)
            cr.move_to(cx + 2, curr_lbl_y)
            PangoCairo.show_layout(cr, layout)

            currencies = ["USD", "EUR", "GBP", "JPY"]
            curr_y = 42
            curr_h = 26
            c_gap = 6
            curr_w = (avail_w - (len(currencies) - 1) * c_gap) / len(currencies)

            for i, curr in enumerate(currencies):
                bx = cx + i * (curr_w + c_gap)
                is_sel = (curr == self.fx_currency)
                is_hov = (curr == self.hovered_fx_curr)

                cr.new_path()
                self._rounded_rect(cr, bx, curr_y, curr_w, curr_h, 6)
                if is_sel:
                    cr.set_source_rgba(C_CYAN[0], C_CYAN[1], C_CYAN[2], 1.0 * p1)
                    cr.fill_preserve()
                    cr.set_source_rgba(1.0, 1.0, 1.0, 0.40 * p1)
                    cr.set_line_width(1.2)
                    cr.stroke()
                    txt_col = (0.02, 0.04, 0.08, 1.0 * p1)
                elif is_hov:
                    cr.set_source_rgba(0.12, 0.18, 0.28, 1.0 * p1)
                    cr.fill_preserve()
                    cr.set_source_rgba(C_CYAN[0], C_CYAN[1], C_CYAN[2], 1.0 * p1)
                    cr.set_line_width(1.2)
                    cr.stroke()
                    txt_col = (1.0, 1.0, 1.0, 1.0 * p1)
                else:
                    cr.set_source_rgba(0.06, 0.10, 0.16, 1.0 * p1)
                    cr.fill_preserve()
                    cr.set_source_rgba(0.18, 0.26, 0.38, 1.0 * p1)
                    cr.set_line_width(1.0)
                    cr.stroke()
                    txt_col = (0.75, 0.84, 0.94, 1.0 * p1)

                layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 8"))
                layout.set_text(curr, -1)
                tw, th = layout.get_pixel_size()
                cr.set_source_rgba(txt_col[0], txt_col[1], txt_col[2], txt_col[3])
                cr.move_to(bx + (curr_w - tw) / 2, curr_y + (curr_h - th) / 2)
                PangoCairo.show_layout(cr, layout)

                self._fx_curr_hitboxes.append((curr, (bx + slide1, curr_y, curr_w, curr_h)))

            # 2. Leverage Selector
            lev_lbl_y = 74
            layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 7.5"))
            layout.set_text("BROKER LEVERAGE", -1)
            cr.set_source_rgba(0.58, 0.64, 0.72, 0.85 * p1)
            cr.move_to(cx + 2, lev_lbl_y)
            PangoCairo.show_layout(cr, layout)

            leverages = ["30:1", "50:1", "100:1", "200:1"]
            lev_y = 88
            lev_h = 24
            l_gap = 6
            lev_w = (avail_w - (len(leverages) - 1) * l_gap) / len(leverages)

            for i, lev in enumerate(leverages):
                bx = cx + i * (lev_w + l_gap)
                is_sel = (lev == self.fx_leverage)
                is_hov = (lev == self.hovered_fx_lev)

                cr.new_path()
                self._rounded_rect(cr, bx, lev_y, lev_w, lev_h, 6)
                if is_sel:
                    cr.set_source_rgba(C_GOLD[0], C_GOLD[1], C_GOLD[2], 1.0 * p1)
                    cr.fill_preserve()
                    cr.set_source_rgba(1.0, 1.0, 1.0, 0.40 * p1)
                    cr.set_line_width(1.2)
                    cr.stroke()
                    txt_col = (0.02, 0.04, 0.08, 1.0 * p1)
                elif is_hov:
                    cr.set_source_rgba(0.12, 0.18, 0.28, 1.0 * p1)
                    cr.fill_preserve()
                    cr.set_source_rgba(C_GOLD[0], C_GOLD[1], C_GOLD[2], 1.0 * p1)
                    cr.set_line_width(1.2)
                    cr.stroke()
                    txt_col = (1.0, 1.0, 1.0, 1.0 * p1)
                else:
                    cr.set_source_rgba(0.06, 0.10, 0.16, 1.0 * p1)
                    cr.fill_preserve()
                    cr.set_source_rgba(0.18, 0.26, 0.38, 1.0 * p1)
                    cr.set_line_width(1.0)
                    cr.stroke()
                    txt_col = (0.75, 0.84, 0.94, 1.0 * p1)

                layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 7.5"))
                layout.set_text(lev, -1)
                tw, th = layout.get_pixel_size()
                cr.set_source_rgba(txt_col[0], txt_col[1], txt_col[2], txt_col[3])
                cr.move_to(bx + (lev_w - tw) / 2, lev_y + (lev_h - th) / 2)
                PangoCairo.show_layout(cr, layout)

                self._fx_lev_hitboxes.append((lev, (bx + slide1, lev_y, lev_w, lev_h)))

            cr.restore()
        else:
            self._fx_curr_hitboxes = []
            self._fx_lev_hitboxes = []

        # ── TIER 2: INSTRUMENT PAIR & PARAMETERS WELL (SOLID) ──
        if p2 > 0.001:
            cr.save()
            cr.translate(slide2, 0)
            self._fx_pair_hitboxes = []
            self._fx_step_hitboxes = []
            self._fx_preset_hitboxes = []

            # 1. Instrument Pairs Selector
            pair_lbl_y = 118
            layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 7.5"))
            layout.set_text("INSTRUMENT PAIR", -1)
            cr.set_source_rgba(0.58, 0.64, 0.72, 0.85 * p2)
            cr.move_to(cx + 2, pair_lbl_y)
            PangoCairo.show_layout(cr, layout)

            # Live spread tag on right
            layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 7.5"))
            layout.set_text(f"SPREAD: {spread_pips}p", -1)
            sp_w, _ = layout.get_pixel_size()
            cr.set_source_rgba(C_CYAN[0], C_CYAN[1], C_CYAN[2], 0.90 * p2)
            cr.move_to(cx + avail_w - sp_w - 2, pair_lbl_y)
            PangoCairo.show_layout(cr, layout)

            pairs = ["EUR/USD", "GBP/USD", "USD/JPY", "XAU/USD"]
            pair_y = 132
            pair_h = 26
            p_gap = 6
            pair_w = (avail_w - (len(pairs) - 1) * p_gap) / len(pairs)

            for i, pair in enumerate(pairs):
                bx = cx + i * (pair_w + p_gap)
                is_sel = (pair == self.fx_pair)
                is_hov = (pair == self.hovered_fx_pair)

                cr.new_path()
                self._rounded_rect(cr, bx, pair_y, pair_w, pair_h, 6)
                if is_sel:
                    cr.set_source_rgba(C_GREEN[0], C_GREEN[1], C_GREEN[2], 1.0 * p2)
                    cr.fill_preserve()
                    cr.set_source_rgba(1.0, 1.0, 1.0, 0.40 * p2)
                    cr.set_line_width(1.2)
                    cr.stroke()
                    txt_col = (0.02, 0.04, 0.08, 1.0 * p2)
                elif is_hov:
                    cr.set_source_rgba(0.12, 0.18, 0.28, 1.0 * p2)
                    cr.fill_preserve()
                    cr.set_source_rgba(C_GREEN[0], C_GREEN[1], C_GREEN[2], 1.0 * p2)
                    cr.set_line_width(1.2)
                    cr.stroke()
                    txt_col = (1.0, 1.0, 1.0, 1.0 * p2)
                else:
                    cr.set_source_rgba(0.06, 0.10, 0.16, 1.0 * p2)
                    cr.fill_preserve()
                    cr.set_source_rgba(0.18, 0.26, 0.38, 1.0 * p2)
                    cr.set_line_width(1.0)
                    cr.stroke()
                    txt_col = (0.75, 0.84, 0.94, 1.0 * p2)

                layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 7.5"))
                layout.set_text(pair, -1)
                tw, th = layout.get_pixel_size()
                cr.set_source_rgba(txt_col[0], txt_col[1], txt_col[2], txt_col[3])
                cr.move_to(bx + (pair_w - tw) / 2, pair_y + (pair_h - th) / 2)
                PangoCairo.show_layout(cr, layout)

                self._fx_pair_hitboxes.append((pair, (bx + slide2, pair_y, pair_w, pair_h)))

            # 2. Recessed Trade Parameters Well
            well_y = 164
            well_h = 166
            well_w = avail_w
            well_x = cx
            self._fx_risk_well_hitbox = (well_x + slide2, well_y, well_w, well_h)

            cr.new_path()
            self._rounded_rect(cr, well_x, well_y, well_w, well_h, 12)
            cr.set_source_rgba(0.04, 0.07, 0.12, 1.0 * p2)
            cr.fill_preserve()
            cr.set_source_rgba(C_GREEN[0], C_GREEN[1], C_GREEN[2], 0.85 * p2)
            cr.set_line_width(1.2)
            cr.stroke()

            # Well Two Columns Layout
            col_gap = 10
            col_w = (well_w - 20 - col_gap) / 2.0
            col1_x = well_x + 10
            col2_x = col1_x + col_w + col_gap

            # ── SECTION A: RISK CAPITAL (LEFT) & STOP LOSS (RIGHT) ──
            r_top = well_y + 8

            # Col 1: Risk Amount
            layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 7.0"))
            layout.set_text("RISK CAPITAL", -1)
            tw1, _ = layout.get_pixel_size()
            cr.set_source_rgba(0.60, 0.70, 0.80, 0.90 * p2)
            cr.move_to(col1_x + (col_w - tw1) / 2, r_top)
            PangoCairo.show_layout(cr, layout)

            r_val_y = r_top + 13
            layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 12.5"))
            layout.set_text(f"{curr_sym}{int(self.fx_risk):,}", -1)
            rw, rh = layout.get_pixel_size()
            cr.set_source_rgba(1.0, 1.0, 1.0, 1.0 * p2)
            cr.move_to(col1_x + (col_w - rw) / 2, r_val_y + 1)
            PangoCairo.show_layout(cr, layout)

            self._draw_fx_step_btn(cr, layout, "-$50", "risk", -50, col1_x, r_val_y, 28, 20, p2, slide2)
            self._draw_fx_step_btn(cr, layout, "+$50", "risk", +50, col1_x + col_w - 28, r_val_y, 28, 20, p2, slide2)

            # Col 1 Risk Pills: $100, $250, $500, $1000
            pre_y = r_val_y + 24
            r_presets = [100, 250, 500, 1000]
            pre_w = (col_w - (len(r_presets) - 1) * 4) / len(r_presets)
            for i, rval in enumerate(r_presets):
                px = col1_x + i * (pre_w + 4)
                self._draw_fx_preset_pill(cr, layout, f"{curr_sym}{rval}", "risk", rval, px, pre_y, pre_w, 17, p2, slide2)

            # Col 2: Stop Loss (PIPs)
            layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 7.0"))
            layout.set_text("STOP LOSS (PIPS)", -1)
            tw2, _ = layout.get_pixel_size()
            cr.set_source_rgba(0.60, 0.70, 0.80, 0.90 * p2)
            cr.move_to(col2_x + (col_w - tw2) / 2, r_top)
            PangoCairo.show_layout(cr, layout)

            layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 12.5"))
            layout.set_text(f"{int(self.fx_sl)}p", -1)
            sw, sh = layout.get_pixel_size()
            cr.set_source_rgba(1.0, 1.0, 1.0, 1.0 * p2)
            cr.move_to(col2_x + (col_w - sw) / 2, r_val_y + 1)
            PangoCairo.show_layout(cr, layout)

            self._draw_fx_step_btn(cr, layout, "-5p", "sl", -5, col2_x, r_val_y, 28, 20, p2, slide2)
            self._draw_fx_step_btn(cr, layout, "+5p", "sl", +5, col2_x + col_w - 28, r_val_y, 28, 20, p2, slide2)

            # Col 2 SL Pills: 10p, 20p, 30p, 50p
            sl_presets = [10, 20, 30, 50]
            sl_pre_w = (col_w - (len(sl_presets) - 1) * 4) / len(sl_presets)
            for i, slval in enumerate(sl_presets):
                px = col2_x + i * (sl_pre_w + 4)
                self._draw_fx_preset_pill(cr, layout, f"{slval}p", "sl", slval, px, pre_y, sl_pre_w, 17, p2, slide2)

            # Divider 1 inside well
            div1_y = pre_y + 22
            cr.set_source_rgba(0.18, 0.26, 0.38, 0.60 * p2)
            cr.set_line_width(1.0)
            cr.move_to(well_x + 10, div1_y)
            cr.line_to(well_x + well_w - 10, div1_y)
            cr.stroke()

            # ── SECTION B: HIGH PRICE (LEFT) & LOW PRICE (RIGHT) ──
            hl_top = div1_y + 5

            # Col 1: High Price
            layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 7.0"))
            layout.set_text("HIGH PRICE", -1)
            tw_h, _ = layout.get_pixel_size()
            cr.set_source_rgba(0.60, 0.70, 0.80, 0.90 * p2)
            cr.move_to(col1_x + (col_w - tw_h) / 2, hl_top)
            PangoCairo.show_layout(cr, layout)

            hl_val_y = hl_top + 13
            layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 11.5"))
            layout.set_text(f"{self.fx_high:.{digits}f}", -1)
            hw, hh = layout.get_pixel_size()
            cr.set_source_rgba(1.0, 1.0, 1.0, 1.0 * p2)
            cr.move_to(col1_x + (col_w - hw) / 2, hl_val_y + 1)
            PangoCairo.show_layout(cr, layout)

            self._draw_fx_step_btn(cr, layout, "-H", "high", -1, col1_x, hl_val_y, 24, 19, p2, slide2)
            self._draw_fx_step_btn(cr, layout, "+H", "high", +1, col1_x + col_w - 24, hl_val_y, 24, 19, p2, slide2)

            # Col 2: Low Price
            layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 7.0"))
            layout.set_text("LOW PRICE", -1)
            tw_l, _ = layout.get_pixel_size()
            cr.set_source_rgba(0.60, 0.70, 0.80, 0.90 * p2)
            cr.move_to(col2_x + (col_w - tw_l) / 2, hl_top)
            PangoCairo.show_layout(cr, layout)

            layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 11.5"))
            layout.set_text(f"{self.fx_low:.{digits}f}", -1)
            lw, lh = layout.get_pixel_size()
            cr.set_source_rgba(1.0, 1.0, 1.0, 1.0 * p2)
            cr.move_to(col2_x + (col_w - lw) / 2, hl_val_y + 1)
            PangoCairo.show_layout(cr, layout)

            self._draw_fx_step_btn(cr, layout, "-L", "low", -1, col2_x, hl_val_y, 24, 19, p2, slide2)
            self._draw_fx_step_btn(cr, layout, "+L", "low", +1, col2_x + col_w - 24, hl_val_y, 24, 19, p2, slide2)

            # Divider 2 inside well
            div2_y = hl_val_y + 24
            cr.set_source_rgba(0.18, 0.26, 0.38, 0.60 * p2)
            cr.set_line_width(1.0)
            cr.move_to(well_x + 10, div2_y)
            cr.line_to(well_x + well_w - 10, div2_y)
            cr.stroke()

            # ── SECTION C: AVAILABLE MARGIN & PRESETS ──
            mrg_top = div2_y + 5
            layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 7.0"))
            layout.set_text("AVAILABLE MARGIN", -1)
            tw_m, _ = layout.get_pixel_size()
            cr.set_source_rgba(0.60, 0.70, 0.80, 0.90 * p2)
            cr.move_to(well_x + (well_w - tw_m) / 2, mrg_top)
            PangoCairo.show_layout(cr, layout)

            mrg_val_y = mrg_top + 13
            layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 11.5"))
            layout.set_text(f"{curr_sym}{int(self.fx_margin):,}", -1)
            mw, mh = layout.get_pixel_size()
            cr.set_source_rgba(1.0, 1.0, 1.0, 1.0 * p2)
            cr.move_to(well_x + (well_w - mw) / 2, mrg_val_y + 1)
            PangoCairo.show_layout(cr, layout)

            self._draw_fx_step_btn(cr, layout, "-$1k", "margin", -1000, well_x + 10, mrg_val_y, 36, 19, p2, slide2)
            self._draw_fx_step_btn(cr, layout, "+$1k", "margin", +1000, well_x + well_w - 46, mrg_val_y, 36, 19, p2, slide2)

            # Margin Presets: $2.5k, $5k, $10k, $25k
            m_pre_y = mrg_val_y + 24
            m_presets = [(2500, "2.5k"), (5000, "5k"), (10000, "10k"), (25000, "25k")]
            m_pre_w = (well_w - 20 - (len(m_presets) - 1) * 6) / len(m_presets)
            for i, (mval, mlbl) in enumerate(m_presets):
                px = well_x + 10 + i * (m_pre_w + 6)
                self._draw_fx_preset_pill(cr, layout, f"{curr_sym}{mlbl}", "margin", mval, px, m_pre_y, m_pre_w, 17, p2, slide2)

            cr.restore()
        else:
            self._fx_pair_hitboxes = []
            self._fx_step_hitboxes = []
            self._fx_preset_hitboxes = []
            self._fx_risk_well_hitbox = None

        # ── TIER 3: CALCULATE ACTION BUTTON & RESULTS READOUT ──
        if p3 > 0.001:
            cr.save()
            cr.translate(slide3, 0)

            # 1. Action Button (Solid Vibrant Matrix Green)
            btn_y = 344
            btn_h = 36
            btn_w = avail_w
            btn_x = cx
            self._fx_calc_btn_hitbox = (btn_x + slide3, btn_y, btn_w, btn_h)

            cr.new_path()
            self._rounded_rect(cr, btn_x, btn_y, btn_w, btn_h, 8)
            if self.hovered_fx_calc:
                cr.set_source_rgba(0.20, 1.0, 0.55, 1.0 * p3)
                cr.fill_preserve()
                cr.set_source_rgba(1.0, 1.0, 1.0, 0.70 * p3)
                cr.set_line_width(1.6)
                cr.stroke()
            else:
                cr.set_source_rgba(C_GREEN[0], C_GREEN[1], C_GREEN[2], 1.0 * p3)
                cr.fill_preserve()
                cr.set_source_rgba(1.0, 1.0, 1.0, 0.35 * p3)
                cr.set_line_width(1.2)
                cr.stroke()

            layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 9.5"))
            layout.set_text("⚡ CALCULATE POSITION SIZE", -1)
            tw, th = layout.get_pixel_size()
            cr.set_source_rgba(0.02, 0.04, 0.08, 1.0 * p3)
            cr.move_to(btn_x + (btn_w - tw) / 2, btn_y + (btn_h - th) / 2)
            PangoCairo.show_layout(cr, layout)

            # 2. Result Well (Recessed Well)
            res_y = 386
            res_h = 126
            res_w = avail_w
            res_x = cx

            cr.new_path()
            self._rounded_rect(cr, res_x, res_y, res_w, res_h, 12)
            cr.set_source_rgba(0.04, 0.07, 0.12, 1.0 * p3)
            cr.fill_preserve()
            cr.set_source_rgba(0.18, 0.28, 0.40, 1.0 * p3)
            cr.set_line_width(1.2)
            cr.stroke()

            res = self.fx_result or {}
            if res.get("error"):
                layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 8.5"))
                layout.set_text(f"ERROR: {res['error']}", -1)
                cr.set_source_rgba(C_RED[0], C_RED[1], C_RED[2], 1.0 * p3)
                cr.move_to(res_x + 12, res_y + 45)
                PangoCairo.show_layout(cr, layout)
            else:
                avg_lots = res.get("avg_lots", 0.0)
                avg_units = res.get("avg_units", 0)
                high_lots = res.get("high_lots", 0.0)
                low_lots = res.get("low_lots", 0.0)
                max_lots = res.get("max_lots", 0.0)
                max_units = res.get("max_units", 0)
                avg_pv = res.get("avg_pip_value", 0.0)
                margin_used = res.get("margin_used", 0.0)
                wcma = res.get("wcma", 0.0)
                util = res.get("utilization", 0.0)
                spread_pips = res.get("spread_pips", 0.0)
                spread_cost = res.get("spread_cost", 0.0)
                eff_sl = res.get("eff_sl", self.fx_sl)

                # Line 1: Primary Average Lots & Units
                layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 10.5"))
                layout.set_text(f"Avg Pos: {avg_lots:.2f} Lots ({avg_units:,} Units)", -1)
                cr.set_source_rgba(C_GREEN[0], C_GREEN[1], C_GREEN[2], 1.0 * p3)
                cr.move_to(res_x + 14, res_y + 9)
                PangoCairo.show_layout(cr, layout)

                # Line 2: High & Low Position Details + Pip Value
                layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 8.0"))
                layout.set_text(f"High: {high_lots:.2f}L  •  Low: {low_lots:.2f}L  •  Pip: {curr_sym}{avg_pv:.2f}", -1)
                cr.set_source_rgba(0.94, 0.96, 1.0, 1.0 * p3)
                cr.move_to(res_x + 14, res_y + 33)
                PangoCairo.show_layout(cr, layout)

                # Line 3: Margin Required & Position Utilization & WCMA
                layout.set_font_description(Pango.FontDescription("JetBrains Mono 7.5"))
                layout.set_text(f"Margin: {curr_sym}{margin_used:,.0f} ({util:.1f}%)  •  WCMA: {curr_sym}{wcma:,.0f}", -1)
                cr.set_source_rgba(C_CYAN[0], C_CYAN[1], C_CYAN[2], 0.95 * p3)
                cr.move_to(res_x + 14, res_y + 56)
                PangoCairo.show_layout(cr, layout)

                # Line 4: Maximum Position Allowed (Max Units / Lots)
                layout.set_font_description(Pango.FontDescription("JetBrains Mono 7.5"))
                layout.set_text(f"Max Capacity: {max_lots:.2f} Lots ({max_units:,} Units)", -1)
                cr.set_source_rgba(0.70, 0.78, 0.88, 0.90 * p3)
                cr.move_to(res_x + 14, res_y + 78)
                PangoCairo.show_layout(cr, layout)

                # Line 5: Pair Spread Cost & Effective SL Distance
                layout.set_font_description(Pango.FontDescription("JetBrains Mono 7.5"))
                layout.set_text(f"Spread: {spread_pips}p ({curr_sym}{spread_cost:.2f})  •  Vol Room: {eff_sl:.1f}p", -1)
                cr.set_source_rgba(C_GOLD[0], C_GOLD[1], C_GOLD[2], 0.90 * p3)
                cr.move_to(res_x + 14, res_y + 100)
                PangoCairo.show_layout(cr, layout)

            cr.restore()
        else:
            self._fx_calc_btn_hitbox = None

    def _draw_fx_step_btn(self, cr, layout, label, field, delta, x, y, w, h, p, slide=0.0):
        is_hov = (self.hovered_fx_step and self.hovered_fx_step[0] == label)
        cr.new_path()
        self._rounded_rect(cr, x, y, w, h, 5)
        if is_hov:
            cr.set_source_rgba(C_GREEN[0], C_GREEN[1], C_GREEN[2], 1.0 * p)
            cr.fill_preserve()
            cr.set_source_rgba(1.0, 1.0, 1.0, 0.50 * p)
            cr.set_line_width(1.2)
            cr.stroke()
            text_col = (0.02, 0.04, 0.08, 1.0 * p)
        else:
            cr.set_source_rgba(0.08, 0.13, 0.20, 1.0 * p)
            cr.fill_preserve()
            cr.set_source_rgba(0.20, 0.30, 0.42, 1.0 * p)
            cr.set_line_width(1.0)
            cr.stroke()
            text_col = (0.80, 0.88, 0.96, 1.0 * p)

        layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 7.0"))
        layout.set_text(label, -1)
        tw, th = layout.get_pixel_size()
        cr.set_source_rgba(text_col[0], text_col[1], text_col[2], text_col[3])
        cr.move_to(x + (w - tw) / 2, y + (h - th) / 2)
        PangoCairo.show_layout(cr, layout)

        self._fx_step_hitboxes.append((label, field, delta, x + slide, y, w, h))

    def _draw_fx_preset_pill(self, cr, layout, label, field, val, x, y, w, h, p, slide=0.0):
        if field == "risk":
            is_sel = (abs(self.fx_risk - float(val)) < 0.1)
        elif field == "sl":
            is_sel = (abs(self.fx_sl - float(val)) < 0.1)
        elif field == "margin":
            is_sel = (abs(self.fx_margin - float(val)) < 1.0)
        else:
            is_sel = False

        is_hov = (self.hovered_fx_preset == (field, val))

        cr.new_path()
        self._rounded_rect(cr, x, y, w, h, 4)
        if is_sel:
            cr.set_source_rgba(C_GREEN[0], C_GREEN[1], C_GREEN[2], 1.0 * p)
            cr.fill_preserve()
            txt_c = (0.02, 0.04, 0.08, 1.0 * p)
        elif is_hov:
            cr.set_source_rgba(0.15, 0.22, 0.32, 1.0 * p)
            cr.fill_preserve()
            cr.set_source_rgba(C_GREEN[0], C_GREEN[1], C_GREEN[2], 1.0 * p)
            cr.set_line_width(1.0)
            cr.stroke()
            txt_c = (1.0, 1.0, 1.0, 1.0 * p)
        else:
            cr.set_source_rgba(0.08, 0.12, 0.18, 1.0 * p)
            cr.fill_preserve()
            cr.set_source_rgba(0.20, 0.28, 0.38, 1.0 * p)
            cr.set_line_width(1.0)
            cr.stroke()
            txt_c = (0.70, 0.80, 0.90, 1.0 * p)

        layout.set_font_description(Pango.FontDescription("JetBrains Mono Bold 6.5"))
        layout.set_text(label, -1)
        tw, th = layout.get_pixel_size()
        cr.set_source_rgba(txt_c[0], txt_c[1], txt_c[2], txt_c[3])
        cr.move_to(x + (w - tw) / 2, y + (h - th) / 2)
        PangoCairo.show_layout(cr, layout)

        self._fx_preset_hitboxes.append((field, val, (x + slide, y, w, h)))



    # ==========================================================================
    # INTERACTION & EVENTS
    # ==========================================================================
    def on_motion(self, _w, event):
        self.hover_x, self.hover_y = event.x, event.y
        self._update_hover()
        self.queue_draw()

    def on_leave(self, *_):
        self.hover_x, self.hover_y = -1, -1
        self.hovered_close = False
        self.hovered_action = -1
        self.hovered_preset = -1
        self.hovered_step = None
        self.hovered_initiate = False
        self.hovered_bg = False
        self.hovered_cancel = False
        self.hovered_fx_curr = None
        self.hovered_fx_lev = None
        self.hovered_fx_pair = None
        self.hovered_fx_step = None
        self.hovered_fx_preset = None
        self.hovered_fx_calc = False
        self.queue_draw()

    def _update_hover(self):
        x, y = self.hover_x, self.hover_y
        self.hovered_close = False
        self.hovered_action = -1
        self.hovered_preset = -1
        self.hovered_step = None
        self.hovered_initiate = False
        self.hovered_bg = False
        self.hovered_cancel = False
        self.hovered_fx_curr = None
        self.hovered_fx_lev = None
        self.hovered_fx_pair = None
        self.hovered_fx_step = None
        self.hovered_fx_preset = None
        self.hovered_fx_calc = False

        if self._close_hitbox:
            bx, by, bw, bh = self._close_hitbox
            if bx <= x <= bx + bw and by <= y <= by + bh:
                self.hovered_close = True
                return

        if self.active_app == "timer":
            if self.timer_counting:
                if self._bg_hitbox:
                    bx, by, bw, bh = self._bg_hitbox
                    if bx <= x <= bx + bw and by <= y <= by + bh:
                        self.hovered_bg = True
                        return
                if self._cancel_hitbox:
                    bx, by, bw, bh = self._cancel_hitbox
                    if bx <= x <= bx + bw and by <= y <= by + bh:
                        self.hovered_cancel = True
                        return
            else:
                for i, hb in enumerate(self._action_hitboxes):
                    bx, by, bw, bh = hb
                    if bx <= x <= bx + bw and by <= y <= by + bh:
                        self.hovered_action = i
                        return
                for i, hb in enumerate(self._preset_hitboxes):
                    bx, by, bw, bh = hb
                    if bx <= x <= bx + bw and by <= y <= by + bh:
                        self.hovered_preset = i
                        return
                for item in self._step_hitboxes:
                    lbl, _, bx, by, bw, bh = item
                    if bx <= x <= bx + bw and by <= y <= by + bh:
                        self.hovered_step = lbl
                        return
                if self._initiate_hitbox:
                    bx, by, bw, bh = self._initiate_hitbox
                    if bx <= x <= bx + bw and by <= y <= by + bh:
                        self.hovered_initiate = True
                        return
        elif self.active_app == "fxcalc":
            for curr, hb in self._fx_curr_hitboxes:
                bx, by, bw, bh = hb
                if bx <= x <= bx + bw and by <= y <= by + bh:
                    self.hovered_fx_curr = curr
                    return
            for lev, hb in self._fx_lev_hitboxes:
                bx, by, bw, bh = hb
                if bx <= x <= bx + bw and by <= y <= by + bh:
                    self.hovered_fx_lev = lev
                    return
            for pair, hb in self._fx_pair_hitboxes:
                bx, by, bw, bh = hb
                if bx <= x <= bx + bw and by <= y <= by + bh:
                    self.hovered_fx_pair = pair
                    return
            for item in self._fx_step_hitboxes:
                lbl, fld, delta, bx, by, bw, bh = item
                if bx <= x <= bx + bw and by <= y <= by + bh:
                    self.hovered_fx_step = (lbl, fld, delta)
                    return
            for item in self._fx_preset_hitboxes:
                fld, val, hb = item
                bx, by, bw, bh = hb
                if bx <= x <= bx + bw and by <= y <= by + bh:
                    self.hovered_fx_preset = (fld, val)
                    return
            if self._fx_calc_btn_hitbox:
                bx, by, bw, bh = self._fx_calc_btn_hitbox
                if bx <= x <= bx + bw and by <= y <= by + bh:
                    self.hovered_fx_calc = True
                    return

    def on_click(self, _w, event):
        if event.button != 1:
            return

        self.hover_x, self.hover_y = event.x, event.y
        self._update_hover()

        if self.hovered_close:
            self.close_wing()
            return

        if self.active_app == "timer":
            if self.timer_counting:
                if self.hovered_bg:
                    self.close_wing()
                    return
                if self.hovered_cancel:
                    abort_timer()
                    self.timer_counting = False
                    if self.timer_source_id:
                        GLib.source_remove(self.timer_source_id)
                        self.timer_source_id = None
                    self.queue_draw()
                    return
            else:
                if self.hovered_action >= 0:
                    self.timer_action = self.hovered_action
                    self.queue_draw()
                    return
                if self.hovered_preset >= 0:
                    self.timer_seconds = PRESETS[self.hovered_preset]["seconds"]
                    self.queue_draw()
                    return
                if self.hovered_step:
                    for item in self._step_hitboxes:
                        lbl, delta, _, _, _, _ = item
                        if lbl == self.hovered_step:
                            self.timer_seconds = max(60, min(86400, self.timer_seconds + delta))
                            self.queue_draw()
                            return
                if self.hovered_initiate:
                    self._arm_timer()
                    return
        elif self.active_app == "fxcalc":
            if self.hovered_fx_curr:
                self.fx_currency = self.hovered_fx_curr
                self._recompute_fxcalc()
                self.queue_draw()
                return
            if self.hovered_fx_lev:
                self.fx_leverage = self.hovered_fx_lev
                self._recompute_fxcalc()
                self.queue_draw()
                return
            if self.hovered_fx_pair:
                self.fx_pair = self.hovered_fx_pair
                cfg = FX_PAIRS_CONFIG.get(self.fx_pair, FX_PAIRS_CONFIG["EUR/USD"])
                self.fx_high = cfg.get("default_high", 1.0580)
                self.fx_low = cfg.get("default_low", 1.0510)
                self._recompute_fxcalc()
                self.queue_draw()
                return
            if self.hovered_fx_step:
                lbl, fld, delta = self.hovered_fx_step
                cfg = FX_PAIRS_CONFIG.get(self.fx_pair, FX_PAIRS_CONFIG["EUR/USD"])
                step = cfg.get("step", 0.0005)
                digits = cfg.get("digits", 4)
                if fld == "risk":
                    self.fx_risk = max(10.0, min(100000.0, self.fx_risk + delta))
                elif fld == "sl":
                    self.fx_sl = max(1.0, min(500.0, self.fx_sl + delta))
                elif fld == "high":
                    self.fx_high = round(max(self.fx_low + step, self.fx_high + delta * step), digits)
                elif fld == "low":
                    self.fx_low = round(max(step, min(self.fx_high - step, self.fx_low + delta * step)), digits)
                elif fld == "margin":
                    self.fx_margin = max(500.0, min(10000000.0, self.fx_margin + delta))
                self._recompute_fxcalc()
                self.queue_draw()
                return
            if self.hovered_fx_preset is not None:
                fld, val = self.hovered_fx_preset
                if fld == "risk":
                    self.fx_risk = float(val)
                elif fld == "sl":
                    self.fx_sl = float(val)
                elif fld == "margin":
                    self.fx_margin = float(val)
                self._recompute_fxcalc()
                self.queue_draw()
                return
            if self.hovered_fx_calc:
                self._recompute_fxcalc()
                self.queue_draw()
                return

    def on_scroll(self, _w, event):
        if self.active_app == "timer" and not self.timer_counting:
            if self._time_well_hitbox:
                bx, by, bw, bh = self._time_well_hitbox
                if bx <= event.x <= bx + bw and by <= event.y <= by + bh:
                    delta = 60 if event.direction == Gdk.ScrollDirection.UP else -60
                    self.timer_seconds = max(60, min(86400, self.timer_seconds + delta))
                    self.queue_draw()
        elif self.active_app == "fxcalc":
            if self._fx_risk_well_hitbox:
                bx, by, bw, bh = self._fx_risk_well_hitbox
                if bx <= event.x <= bx + bw and by <= event.y <= by + bh:
                    rel_y = event.y - by
                    rel_x = event.x - bx
                    if rel_y > bh * 0.65:
                        delta = 500.0 if event.direction == Gdk.ScrollDirection.UP else -500.0
                        self.fx_margin = max(500.0, min(10000000.0, self.fx_margin + delta))
                    elif rel_x > bw * 0.5:
                        delta = 1.0 if event.direction == Gdk.ScrollDirection.UP else -1.0
                        self.fx_sl = max(1.0, min(500.0, self.fx_sl + delta))
                    else:
                        delta = 25.0 if event.direction == Gdk.ScrollDirection.UP else -25.0
                        self.fx_risk = max(10.0, min(100000.0, self.fx_risk + delta))
                    self._recompute_fxcalc()
                    self.queue_draw()
                    return

    def on_key_press(self, _widget, event):
        if event.keyval == Gdk.KEY_Escape:
            self.close_wing()
            return True
        return False

    def _arm_timer(self):
        """Initiates daemon and arms timer."""
        now = time.time()
        self.timer_target = now + self.timer_seconds
        self.timer_active_total = self.timer_seconds
        self.timer_counting = True

        act = ACTIONS[self.timer_action]

        st = {
            "target_timestamp": self.timer_target,
            "total_seconds": self.timer_active_total,
            "action": act["id"],
            "action_label": act["label"],
            "command": " ".join(act["cmd"]),
            "daemon_pid": 0,
            "created_at": now
        }
        try:
            with open(STATE_FILE, "w") as f:
                json.dump(st, f, indent=2)
        except Exception:
            pass

        cmd_daemon = [
            sys.executable,
            "/opt/floworkos/engine/shutdown_timer/shutdown_timer.py",
            "--daemon",
            str(self.timer_target),
            act["id"]
        ]
        proc = subprocess.Popen(
            cmd_daemon,
            start_new_session=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )

        st["daemon_pid"] = proc.pid
        try:
            with open(STATE_FILE, "w") as f:
                json.dump(st, f, indent=2)
        except Exception:
            pass

        mins_left = max(1, self.timer_seconds // 60)
        try:
            subprocess.Popen([
                "notify-send",
                "-u", "normal",
                "-a", "Flowork Power Engine",
                "-i", "system-shutdown-symbolic",
                f"⏱️ {act['label']} Timer Armed (Left Wing)",
                f"System will {act['label'].lower()} in {mins_left} min. Backed by persistent daemon."
            ])
        except Exception:
            pass

        self._start_timer_ticker()
        self.queue_draw()

    def on_destroy(self, *_):
        if self.timer_source_id:
            GLib.source_remove(self.timer_source_id)
        if self.anim_id:
            GLib.source_remove(self.anim_id)

    def _rounded_rect(self, cr, x, y, w, h, r):
        cr.new_path()
        cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
        cr.arc(x + w - r, y + r, r, 1.5 * math.pi, 2 * math.pi)
        cr.arc(x + w - r, y + h - r, r, 0, 0.5 * math.pi)
        cr.arc(x + r, y + h - r, r, 0.5 * math.pi, math.pi)
        cr.close_path()


# ==============================================================================
# CYBER WING SERVICE & DAEMON IPC LISTENER
# ==============================================================================
class CyberWingService:
    def __init__(self):
        self.left_wing = CyberWingWindow("left")
        self.right_wing = CyberWingWindow("right")
        self._setup_ipc()

    def _setup_ipc(self):
        if os.path.exists(SOCK_PATH):
            try:
                os.remove(SOCK_PATH)
            except Exception:
                pass

        self.server_sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.server_sock.bind(SOCK_PATH)
        self.server_sock.listen(5)
        self.server_sock.setblocking(False)

        GLib.io_add_watch(self.server_sock.fileno(), GLib.IO_IN, self._on_client_connect)

    def _on_client_connect(self, source, condition):
        try:
            conn, _ = self.server_sock.accept()
            conn.setblocking(True)
            data = conn.recv(1024).decode("utf-8").strip()
            conn.close()
            if data:
                self._handle_command(data)
        except Exception:
            pass
        return True

    def _handle_command(self, cmd_line: str):
        # e.g., "toggle left timer", "open left timer", "close left", etc.
        parts = cmd_line.split()
        if not parts:
            return

        action = parts[0].lower()
        side = parts[1].lower() if len(parts) > 1 else "left"
        app = parts[2].lower() if len(parts) > 2 else "timer"

        target_wing = self.left_wing if side == "left" else self.right_wing

        if action == "toggle":
            target_wing.toggle_app(app)
        elif action == "open":
            target_wing.open_app(app)
        elif action == "close":
            target_wing.close_wing()
        elif action == "abort":
            abort_timer()


# ==============================================================================
# CLI IPC CLIENT OR SERVER ENTRYPOINT
# ==============================================================================
def send_ipc(command: str) -> bool:
    """Attempts to send command to existing Cyber Wing daemon."""
    if not os.path.exists(SOCK_PATH):
        return False
    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.connect(SOCK_PATH)
        s.sendall(command.encode("utf-8"))
        s.close()
        return True
    except Exception:
        return False


def main():
    signal.signal(signal.SIGINT, signal.SIG_DFL)

    args = sys.argv[1:]
    cmd_str = " ".join(args) if args else "toggle left timer"

    # If already running as daemon service, send IPC command and return
    if send_ipc(cmd_str):
        print(f"Dispatched command to Cyber Wing service: {cmd_str}")
        return

    # If daemon is not running and command is to close/abort, nothing to do
    if cmd_str.startswith("close") or cmd_str.startswith("abort"):
        return

    # Otherwise, start service and execute initial command
    service = CyberWingService()
    service._handle_command(cmd_str)
    Gtk.main()


if __name__ == "__main__":
    main()
