# SPDX-License-Identifier: BSD-3-Clause
"""ChromeOS-IA Material Design 3 UI for Amelia Settings (GTK4 + Libadwaita)."""

import argparse
import sys

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, Gtk  # noqa: E402

from .backend import SettingsBackend  # noqa: E402
from .models import SectionSpec, SettingItem  # noqa: E402
from .routes import get_section  # noqa: E402

SETTINGS_CSS = b"""
.amelia-sidebar {
  background-color: @sidebar_bg_color;
}
.amelia-search-pill {
  border-radius: 9999px;
  min-height: 40px;
  padding-left: 12px;
  padding-right: 12px;
}
.amelia-section-row {
  border-radius: 9999px;
  margin: 2px 8px;
  padding: 6px 10px;
}
.amelia-section-row:selected {
  background-color: alpha(@accent_bg_color, 0.22);
  color: @accent_color;
}
"""


class AmeliaSettingsWindow(Adw.ApplicationWindow):
    """Main Settings window following ChromeOS Settings IA."""

    def __init__(self, app: Adw.Application, backend: SettingsBackend) -> None:
        super().__init__(application=app, title="Settings")
        self.backend = backend
        self.set_default_size(980, 680)
        self.set_size_request(640, 480)

        self._toast_overlay = Adw.ToastOverlay()
        self.set_content(self._toast_overlay)

        self._split_view = Adw.NavigationSplitView()
        self._split_view.set_min_sidebar_width(240)
        self._split_view.set_max_sidebar_width(300)
        self._toast_overlay.set_child(self._split_view)

        self._section_rows: dict[str, Gtk.ListBoxRow] = {}
        self._current_section_id: str = "network"

        self._build_sidebar()
        self._build_content_shell()
        self.navigate_to("network")

    def _build_sidebar(self) -> None:
        sidebar_toolbar = Adw.ToolbarView()
        sidebar_toolbar.add_css_class("amelia-sidebar")

        header = Adw.HeaderBar()
        header.set_show_end_title_buttons(False)
        title = Adw.WindowTitle(title="Settings", subtitle="Amelia Shell")
        header.set_title_widget(title)
        sidebar_toolbar.add_top_bar(header)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.set_margin_top(6)
        box.set_margin_bottom(12)

        self._search_entry = Gtk.SearchEntry()
        self._search_entry.set_placeholder_text("Search settings…")
        self._search_entry.add_css_class("amelia-search-pill")
        self._search_entry.set_margin_start(10)
        self._search_entry.set_margin_end(10)
        self._search_entry.connect("search-changed", self._on_search_changed)
        box.append(self._search_entry)

        scrolled = Gtk.ScrolledWindow()
        scrolled.set_vexpand(True)
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)

        self._sidebar_list = Gtk.ListBox()
        self._sidebar_list.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self._sidebar_list.add_css_class("navigation-sidebar")
        self._sidebar_list.connect("row-selected", self._on_section_selected)

        for section in self.backend.list_sections():
            row = Gtk.ListBoxRow()
            row.add_css_class("amelia-section-row")
            row._section_id = section.id  # type: ignore[attr-defined]

            hbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            hbox.set_margin_top(6)
            hbox.set_margin_bottom(6)
            hbox.set_margin_start(6)
            hbox.set_margin_end(6)

            icon = Gtk.Image.new_from_icon_name(section.icon_name)
            icon.set_pixel_size(18)
            hbox.append(icon)

            label = Gtk.Label(label=section.title, xalign=0.0)
            label.set_hexpand(True)
            hbox.append(label)

            row.set_child(hbox)
            self._sidebar_list.append(row)
            self._section_rows[section.id] = row

        scrolled.set_child(self._sidebar_list)
        box.append(scrolled)
        sidebar_toolbar.set_content(box)

        sidebar_page = Adw.NavigationPage.new(sidebar_toolbar, "Settings")
        self._split_view.set_sidebar(sidebar_page)

    def _build_content_shell(self) -> None:
        self._content_toolbar = Adw.ToolbarView()
        content_header = Adw.HeaderBar()
        self._content_title = Adw.WindowTitle(title="Network", subtitle="")
        content_header.set_title_widget(self._content_title)
        self._content_toolbar.add_top_bar(content_header)

        self._content_scroll = Gtk.ScrolledWindow()
        self._content_scroll.set_vexpand(True)
        self._content_toolbar.set_content(self._content_scroll)

        content_page = Adw.NavigationPage.new(self._content_toolbar, "Details")
        self._split_view.set_content(content_page)

    def navigate_to(self, section_id: str, subpage_id: str | None = None) -> None:
        section = get_section(section_id) or self.backend.list_sections()[0]
        self._current_section_id = section.id

        row = self._section_rows.get(section.id)
        if row and self._sidebar_list.get_selected_row() is not row:
            self._sidebar_list.select_row(row)

        self._render_section(section, highlight_subpage=subpage_id)

    def _on_section_selected(
        self, _listbox: Gtk.ListBox, row: Gtk.ListBoxRow | None
    ) -> None:
        if row is None:
            return
        section_id = getattr(row, "_section_id", None)
        if not section_id:
            return
        if self._search_entry.get_text().strip():
            self._search_entry.set_text("")
        section = get_section(section_id)
        if section:
            self._current_section_id = section.id
            self._render_section(section)

    def _on_search_changed(self, entry: Gtk.SearchEntry) -> None:
        query = entry.get_text().strip()
        if not query:
            section = get_section(self._current_section_id)
            if section:
                self._render_section(section)
            return

        results = self.backend.search(query)
        self._content_title.set_title(f'Search: "{query}"')
        self._content_title.set_subtitle(f"{len(results)} result(s)")

        page = Adw.PreferencesPage()
        group = Adw.PreferencesGroup(title="Matching settings")
        if not results:
            empty_row = Adw.ActionRow(
                title="No matching settings",
                subtitle="Try searching for Wi-Fi, Bluetooth, Display, Dark theme, or Power.",
            )
            group.add(empty_row)
        else:
            for item in results:
                group.add(self._build_setting_row(item, show_section=True))
        page.add(group)
        self._content_scroll.set_child(page)

    def _render_section(
        self, section: SectionSpec, highlight_subpage: str | None = None
    ) -> None:
        self._content_title.set_title(section.title)
        self._content_title.set_subtitle(section.subtitle)

        page = Adw.PreferencesPage()
        items = self.backend.list_items(section.id)
        items_by_subpage: dict[str, list[SettingItem]] = {}
        for item in items:
            items_by_subpage.setdefault(item.subpage_id, []).append(item)

        subpages = section.subpages
        if highlight_subpage:
            ordered = sorted(
                subpages, key=lambda sp: 0 if sp.id == highlight_subpage else 1
            )
        else:
            ordered = list(subpages)

        for subpage in ordered:
            group = Adw.PreferencesGroup(
                title=subpage.title,
                description=subpage.subtitle,
            )
            sub_items = items_by_subpage.get(subpage.id, [])
            if not sub_items:
                placeholder = Adw.ActionRow(
                    title="Not yet wired",
                    subtitle=f"Provider hooks for {section.id}/{subpage.id} will appear here.",
                )
                placeholder.set_sensitive(False)
                group.add(placeholder)
            else:
                for item in sub_items:
                    group.add(self._build_setting_row(item))
            page.add(group)

        self._content_scroll.set_child(page)

    def _build_setting_row(
        self, item: SettingItem, show_section: bool = False
    ) -> Gtk.Widget:
        subtitle = item.subtitle
        if show_section:
            sec = get_section(item.section_id)
            sec_title = sec.title if sec else item.section_id
            subtitle = f"{sec_title} — {subtitle}" if subtitle else sec_title

        current_value = self.backend.get_value(item.key)

        if item.control_type == "toggle":
            row = Adw.SwitchRow(title=item.title, subtitle=subtitle)
            row.set_active(bool(current_value))
            row.connect("notify::active", self._on_switch_toggled, item)
            return row

        if item.control_type == "choice" and item.choices:
            row = Adw.ComboRow(title=item.title, subtitle=subtitle)
            model = Gtk.StringList.new([label for _, label in item.choices])
            row.set_model(model)
            selected_idx = 0
            for idx, (val, _) in enumerate(item.choices):
                if str(val) == str(current_value):
                    selected_idx = idx
                    break
            row.set_selected(selected_idx)
            row.connect("notify::selected", self._on_combo_changed, item)
            return row

        if item.control_type == "action":
            row = Adw.ActionRow(title=item.title, subtitle=subtitle)
            row.set_activatable(True)
            row.add_suffix(Gtk.Image.new_from_icon_name("go-next-symbolic"))
            row.connect("activated", self._on_action_activated, item)
            return row

        row = Adw.ActionRow(title=item.title, subtitle=subtitle)
        val_label = Gtk.Label(label=str(current_value if current_value is not None else ""))
        val_label.add_css_class("dim-label")
        row.add_suffix(val_label)
        return row

    def _on_switch_toggled(
        self, row: Adw.SwitchRow, _pspec: object, item: SettingItem
    ) -> None:
        ok, msg = self.backend.set_value(item.key, row.get_active())
        if not ok:
            self._toast_overlay.add_toast(Adw.Toast.new(msg))

    def _on_combo_changed(
        self, row: Adw.ComboRow, _pspec: object, item: SettingItem
    ) -> None:
        idx = row.get_selected()
        if 0 <= idx < len(item.choices):
            val = item.choices[idx][0]
            ok, msg = self.backend.set_value(item.key, val)
            if not ok:
                self._toast_overlay.add_toast(Adw.Toast.new(msg))

    def _on_action_activated(self, _row: Adw.ActionRow, item: SettingItem) -> None:
        ok, msg = self.backend.trigger_action(item.key)
        if not ok or msg:
            self._toast_overlay.add_toast(Adw.Toast.new(msg))


class AmeliaSettingsApp(Adw.Application):
    def __init__(self, backend: SettingsBackend | None = None) -> None:
        super().__init__(
            application_id="org.amelia.Settings",
            flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE,
        )
        self.backend = backend or SettingsBackend()
        self._window: AmeliaSettingsWindow | None = None

    def do_startup(self) -> None:
        Adw.Application.do_startup(self)
        provider = Gtk.CssProvider()
        provider.load_from_data(SETTINGS_CSS)
        display = Gdk.Display.get_default()
        if display is not None:
            Gtk.StyleContext.add_provider_for_display(
                display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
            )

    def do_activate(self) -> None:
        if self._window is None:
            self._window = AmeliaSettingsWindow(self, self.backend)
        self._window.present()

    def do_command_line(self, command_line: Gio.ApplicationCommandLine) -> int:
        parser = argparse.ArgumentParser(prog="amelia-settings", add_help=False)
        parser.add_argument("--section", default=None)
        parser.add_argument("--subpage", default=None)
        args, _ = parser.parse_known_args(command_line.get_arguments()[1:])

        self.activate()
        if self._window is not None and args.section:
            self._window.navigate_to(args.section, args.subpage)
        return 0


def main(argv: list[str] | None = None) -> int:
    app = AmeliaSettingsApp()
    return app.run(argv if argv is not None else sys.argv)
