# ba_meta require api 9

# Made by Vishal / Vishuuu / Vishal338
# Made for everyone who uses it.
# Let's you edit Plugins which are in your device.
# Doesn't work for workspaces.
# Safefy Point: Don't mess with the code
# or you might lose all your plugins.
#
# Ported from API 8 to API 9.

from __future__ import annotations

import logging
import os
from typing import assert_never, override

import babase as ba
import bascenev1 as bs
import bauiv1 as bui
from bauiv1lib import popup
from bauiv1lib.confirm import ConfirmWindow
from bauiv1lib.settings.plugins import PluginWindow, Category
import bauiv1lib.settings.plugins as plugs


class EditModWindow(bui.MainWindow):
    """Window for viewing/editing plugins."""

    def __init__(
        self,
        transition: str | None = 'in_right',
        origin_widget: bui.Widget | None = None,
        plugin: str | None = None,
        view_type: str | None = None,
    ):
        # pylint: disable=too-many-statements
        # pylint: disable=too-many-locals
        # pylint: disable=too-many-branches
        app = bui.app
        assert app.classic is not None
        uiscale = app.ui_v1.uiscale

        self._width = 870.0 if uiscale is bui.UIScale.SMALL else 670.0
        self._x_inset = 100 if uiscale is bui.UIScale.SMALL else 0
        self._height = (
            390.0
            if uiscale is bui.UIScale.SMALL
            else 450.0 if uiscale is bui.UIScale.MEDIUM else 520.0
        )
        top_extra = 10 if uiscale is bui.UIScale.SMALL else 0
        self._theme = app.config.get('Plugin Editor Theme', 'default')

        root_extra: dict = {}
        if self._theme == 'dark':
            root_extra['color'] = (0.13, 0.13, 0.13)

        # In API 9 main windows handle their own in/out transitions
        # (and scaling from an origin widget), so we just hand the
        # transition and origin_widget up to MainWindow.
        super().__init__(
            root_widget=bui.containerwidget(
                size=(self._width, self._height + top_extra),
                toolbar_visibility='menu_minimal',
                scale=(
                    2.06
                    if uiscale is bui.UIScale.SMALL
                    else 1.4 if uiscale is bui.UIScale.MEDIUM else 1.0
                ),
                stack_offset=(
                    (0, -25) if uiscale is bui.UIScale.SMALL else (0, 0)
                ),
                **root_extra,
            ),
            transition=transition,
            origin_widget=origin_widget,
        )

        self._scroll_width = self._width - (100 + 2 * self._x_inset)
        self._scroll_height = self._height - 115.0
        self._sub_width = self._scroll_width * 0.95
        self._sub_height = 724.0

        Plugin_Name = 'plugin_editor'
        self._plugin = plugin if plugin is not None else ''
        self._view_type = view_type if view_type is not None else 'view'
        self._lines: list[str] = []
        self._original_lines: list[str] = []
        self._widgets: list[bui.Widget] = []
        self._plug_lines: list[str] = []
        self._selected_line_widget: bui.Widget | None = None
        self._line_num: bui.Widget | None = None
        self._timer: bui.AppTimer | None = None
        self._tint_node: bs.Node | None = None
        self._tint: tuple[float, float, float] | None = None
        self._saving = False
        self._shown = False
        self._plug_path = str(app.env.python_directory_user or '')
        self._plug_file = os.path.join(self._plug_path, self._plugin + '.py')
        self._plug_exists = os.path.exists(self._plug_file)
        self._same_plug = self._plug_exists and (
            os.path.abspath(__file__) == os.path.abspath(self._plug_file)
        )

        if self._theme == 'dark':
            self._apply_dark_tint()

        if uiscale is bui.UIScale.SMALL:
            bui.containerwidget(
                edit=self._root_widget, on_cancel_call=self._back_button_clicked
            )
            self._back_button: bui.Widget | None = None
        else:
            self._back_button = bui.buttonwidget(
                parent=self._root_widget,
                position=(53 + self._x_inset, self._height - 60),
                size=(60, 60),
                scale=0.8,
                autoselect=True,
                label=bui.charstr(bui.SpecialChar.BACK),
                button_type='backSmall',
                on_select_call=bui.Call(self._update_line_num),
                on_activate_call=bui.Call(self._back_button_clicked),
            )
            bui.containerwidget(
                edit=self._root_widget, cancel_button=self._back_button
            )

        if not self._same_plug and self._plug_exists:
            self._line_num = bui.textwidget(
                parent=self._root_widget,
                position=(
                    self._width
                    * (0.25 if uiscale is bui.UIScale.SMALL else 0.175),
                    self._height - 60,
                ),
                size=(120, 30),
                text='1',
                color=(0.75, 0.7, 0.8),
                h_align='center',
                v_align='center',
                selectable=True,
                always_highlight=True,
                editable=True,
            )

        self._title_text = bui.textwidget(
            parent=self._root_widget,
            position=(self._width * 0.5, self._height - 41),
            size=(0, 0),
            text=bui.Lstr(value=(self._plugin + '.py')),
            color=app.ui_v1.title_color,
            maxwidth=170,
            h_align='center',
            v_align='center',
        )

        if self._same_plug:
            bui.textwidget(
                parent=self._root_widget,
                position=(self._width * 0.5, self._height * 0.6),
                size=(0, 0),
                text=bui.Lstr(
                    value=f'You can\'t {self._view_type} the Editor, you PSYCHO!'
                ),
                color=(0.7, 0.8, 0.7),
                h_align='center',
                v_align='center',
            )
            if Plugin_Name != self._plugin:
                bui.textwidget(
                    parent=self._root_widget,
                    position=(self._width * 0.5, self._height * 0.5),
                    size=(0, 0),
                    text=bui.Lstr(value='You tryna change the file name? HAHAHA!'),
                    color=(0.7, 0.8, 0.7),
                    h_align='center',
                    v_align='center',
                )

        if self._same_plug:
            return

        if not self._plug_exists:
            bui.textwidget(
                parent=self._root_widget,
                position=(self._width * 0.5, self._height * 0.6),
                size=(0, 0),
                text=bui.Lstr(
                    value='Either this is a Workspace Plugin or I can\'t find this.'
                ),
                color=(0.7, 0.8, 0.7),
                h_align='center',
                v_align='center',
            )
            return

        try:
            with open(self._plug_file, 'r', encoding='utf-8') as plug_code:
                self._plug_lines = plug_code.readlines()
        except Exception:
            logging.exception('Error reading plugin file %s.', self._plug_file)
            bui.textwidget(
                parent=self._root_widget,
                position=(self._width * 0.5, self._height * 0.6),
                size=(0, 0),
                text=bui.Lstr(value='Couldn\'t read this file.'),
                color=(0.8, 0.5, 0.5),
                h_align='center',
                v_align='center',
            )
            return

        self._shown = True
        if self._view_type == 'edit':
            self._add_line_button = bui.buttonwidget(
                parent=self._root_widget,
                position=(self._width * 0.5 + 100, self._height - 60),
                button_type='square',
                size=(30, 30),
                label='+',
                on_activate_call=bui.Call(self._add_line),
            )
            self._remove_line_button = bui.buttonwidget(
                parent=self._root_widget,
                position=(self._width * 0.5 + 145, self._height - 60),
                button_type='square',
                size=(30, 30),
                label='-',
                color=(1, 0, 0),
                on_activate_call=bui.Call(self._remove_line),
            )
            self._save_button = bui.buttonwidget(
                parent=self._root_widget,
                position=(self._width * 0.5 + 190, self._height - 60),
                size=(80, 30),
                label='Save',
                on_activate_call=lambda: ConfirmWindow(
                    action=self._save_button_clicked
                ),
            )
            bui.widget(
                edit=self._save_button,
                right_widget=self._save_button,
                up_widget=self._save_button,
            )

        self._scrollwidget = bui.scrollwidget(
            parent=self._root_widget,
            position=(50 + self._x_inset, 50),
            simple_culling_v=20.0,
            highlight=False,
            size=(self._scroll_width, self._scroll_height),
            selection_loops_to_parent=True,
            claims_left_right=True,
        )
        bui.widget(edit=self._scrollwidget, right_widget=self._scrollwidget)

        self._longest_len = 0
        for line in self._plug_lines:
            line = line[:-1] if line.endswith('\n') else line
            self._lines.append(line)
            if self._longest_len < len(line):
                self._longest_len = len(line)
        if not self._lines:
            self._lines.append('')
        self._original_lines = self._lines.copy()

        plug_line_height = 18
        sub_width = self._scroll_width
        sub_height = (len(self._lines) + 1) * plug_line_height
        self._subcontainer = bui.containerwidget(
            parent=self._scrollwidget,
            size=(sub_width, sub_height),
            background=False,
        )

        down_target = (
            self._subcontainer
            if self._selected_line_widget is None
            else self._selected_line_widget
        )
        # The back button doesn't exist at small ui-scale.
        if self._back_button is not None:
            bui.widget(
                edit=self._back_button,
                right_widget=self._line_num,
                down_widget=down_target,
            )
        bui.widget(
            edit=self._line_num,
            up_widget=self._line_num,
            down_widget=down_target,
        )
        if self._view_type == 'edit':
            bui.widget(
                edit=self._add_line_button,
                up_widget=self._add_line_button,
                down_widget=down_target,
            )
            bui.widget(
                edit=self._remove_line_button,
                up_widget=self._remove_line_button,
                down_widget=down_target,
            )

        self._show_lines()
        # Use a weak-call so this timer never keeps our window alive.
        self._timer = bui.AppTimer(
            0.1, bui.WeakCall(self._update_line_num), repeat=True
        )

    @override
    def get_main_window_state(self) -> bui.MainWindowState:
        # Support recreating our window for back/refresh purposes.
        cls = type(self)
        plugin = self._plugin
        view_type = self._view_type
        return bui.BasicMainWindowState(
            create_call=lambda transition, origin_widget: cls(
                transition=transition,
                origin_widget=origin_widget,
                plugin=plugin,
                view_type=view_type,
            )
        )

    @override
    def on_main_window_close(self) -> None:
        # Called before we transition out (back, replace, etc.).
        self._timer = None
        self._restore_tint()

    def _apply_dark_tint(self) -> None:
        try:
            activity = bs.get_foreground_host_activity()
            if activity is None:
                return
            node = activity.globalsnode
            self._tint = node.tint
            self._tint_node = node
            node.tint = (0.4, 0.4, 0.4)
        except Exception:
            logging.exception('Error applying dark tint.')

    def _restore_tint(self) -> None:
        node = self._tint_node
        tint = self._tint
        self._tint_node = None
        self._tint = None
        if node is None or tint is None:
            return
        try:
            if node.exists():
                node.tint = tint
        except Exception:
            logging.exception('Error restoring tint.')

    def _show_lines(self) -> None:

        sub_height = (len(self._lines) + 1) * 18
        bui.containerwidget(
            edit=self._subcontainer, size=(self._scroll_width, sub_height)
        )

        self._widgets = []
        y_num = 18 * (len(self._lines) - 1) + 10
        for num, line in enumerate(self._lines):
            bui.textwidget(
                parent=self._subcontainer,
                position=(23, y_num + 9),
                size=(0, 0),
                scale=0.5,
                text=str(num + 1),
                h_align='right',
                v_align='center',
            )
            abc = bui.textwidget(
                parent=self._subcontainer,
                position=(-151, y_num),
                size=(880, 18),
                color=(1.2, 1.2, 1.2),
                scale=0.6,
                text=line,
                selectable=True,
                maxwidth=527,
                h_align='left',
                v_align='center',
                always_highlight=True,
            )
            bui.widget(
                edit=abc,
                left_widget=self._back_button,
                right_widget=(
                    self._add_line_button if self._view_type == 'edit' else abc
                ),
            )

            def edit_them(obj):
                if self._view_type == 'edit':
                    self._un_editable_all()
                    try:
                        bui.textwidget(edit=obj, editable=True)
                    except Exception:
                        pass
                    self._save_code()
                self._selected_line_widget = obj
                if self._line_num is not None:
                    try:
                        bui.textwidget(
                            edit=self._line_num,
                            text=str(self._widgets.index(obj) + 1),
                        )
                    except Exception:
                        pass

            bui.textwidget(
                edit=abc,
                on_select_call=bui.Call(edit_them, abc),
                on_activate_call=bui.Call(edit_them, abc),
            )
            y_num -= 18
            self._widgets.append(abc)

    def _un_editable_all(self) -> None:
        for line in self._widgets:
            bui.textwidget(edit=line, editable=False)

    def _remove_line(self) -> None:
        if self._selected_line_widget is None:
            bui.screenmessage('Line is not selected.')
            return
        index = self._widgets.index(self._selected_line_widget)
        self._lines.pop(index)
        if len(self._lines) == 0:
            self._lines.append('')
        self._clear_scroll_widget()
        self._show_lines()
        bui.containerwidget(
            edit=self._subcontainer,
            selected_child=self._widgets[index - 1 if index > 0 else 0],
        )
        self._selected_line_widget = self._widgets[index - 1 if index > 0 else 0]

    def _add_line(self) -> None:
        if self._selected_line_widget is None:
            bui.screenmessage('Line is not selected.')
            return
        index = self._widgets.index(self._selected_line_widget)
        spaces = ''
        for ch in self._lines[index]:
            if ch != ' ':
                break
            spaces += ch
        if self._lines[index][-1:] == ':':
            spaces += '    '
        self._lines.insert(index + 1, spaces)
        self._clear_scroll_widget()
        self._show_lines()
        bui.containerwidget(
            edit=self._subcontainer, selected_child=self._widgets[index + 1]
        )
        self._selected_line_widget = self._widgets[index + 1]

    def _save_code(self) -> None:
        for num, widget in enumerate(self._widgets):
            self._lines[num] = bui.textwidget(
                parent=self._subcontainer, query=widget
            )

    def _save_button_clicked(self) -> None:
        if self._saving:
            return
        self._saving = True
        self._save_code()
        try:
            with open(self._plug_file, 'w', encoding='utf-8') as file:
                file.writelines([line + '\n' for line in self._lines])
        except Exception:
            logging.exception('Error saving plugin file %s.', self._plug_file)
            bui.screenmessage(
                f'Error saving {self._plugin}.py', color=(1.0, 0.0, 0.0)
            )
            bui.getsound('error').play()
            self._saving = False
            return
        bui.screenmessage(self._plugin + '.py Saved')
        self._saving = False
        self._do_back()

    def _update_line_num(self) -> None:
        # Nothing to do if we have no line-number box or are going away.
        if self._line_num is None or not self._root_widget:
            return
        try:
            index = int(bui.textwidget(query=self._line_num))
            if index < 1:
                return
            if self._widgets[index - 1] != self._selected_line_widget:
                bui.containerwidget(
                    edit=self._subcontainer,
                    selected_child=self._widgets[index - 1],
                    visible_child=self._widgets[index - 1],
                )
                self._selected_line_widget = self._widgets[index - 1]
        except (IndexError, ValueError, AttributeError, ba.WidgetNotFoundError):
            pass

    def _clear_scroll_widget(self) -> None:
        existing_widgets = self._subcontainer.get_children()
        if existing_widgets:
            for i in existing_widgets:
                i.delete()

    def _back_button_clicked(self) -> None:
        if self._view_type == 'edit' and not self._same_plug and self._shown:
            ConfirmWindow(action=self._do_back)
        else:
            self._do_back()

    def _do_back(self) -> None:
        # no-op if our underlying widget is dead or on its way out.
        if not self._root_widget or self._root_widget.transitioning_out:
            return
        # API 9: the main-window system takes care of transitions and of
        # bringing back whatever window we came from (the plugin list).
        self.main_window_back()


class Plugin_Window(PluginWindow):
    """Plugin list window with an added View/Edit/Settings menu."""

    def __init__(
        self,
        transition: str | None = 'in_right',
        origin_widget: bui.Widget | None = None,
    ):
        self._menu_info: list = []
        self._popup_type: str | None = None
        super().__init__(transition, origin_widget)

    @override
    def _show_category_options(self) -> None:
        self._popup_type = 'category'
        super()._show_category_options()

    @override
    def _show_plugins(self) -> None:
        # pylint: disable=too-many-locals
        # pylint: disable=too-many-branches
        # pylint: disable=too-many-statements
        plugspecs = bui.app.plugins.plugin_specs
        plugstates: dict[str, dict] = bui.app.config.setdefault('Plugins', {})
        assert isinstance(plugstates, dict)

        plug_line_height = 50
        sub_width = self._scroll_width
        num_enabled = 0
        num_disabled = 0

        plugspecs_sorted = sorted(plugspecs.items())

        bui.textwidget(
            edit=self._no_plugins_installed_text,
            text='',
        )

        for _classpath, plugspec in plugspecs_sorted:
            # counting number of enabled and disabled plugins
            if plugspec.enabled:
                num_enabled += 1
            else:
                num_disabled += 1

        if self._category is Category.ALL:
            sub_height = len(plugspecs) * plug_line_height
            bui.containerwidget(
                edit=self._subcontainer, size=(self._scroll_width, sub_height)
            )
        elif self._category is Category.ENABLED:
            sub_height = num_enabled * plug_line_height
            bui.containerwidget(
                edit=self._subcontainer, size=(self._scroll_width, sub_height)
            )
        elif self._category is Category.DISABLED:
            sub_height = num_disabled * plug_line_height
            bui.containerwidget(
                edit=self._subcontainer, size=(self._scroll_width, sub_height)
            )
        else:
            # Make sure we handle all cases.
            assert_never(self._category)

        num_shown = 0
        for classpath, plugspec in plugspecs_sorted:
            plugin = plugspec.plugin
            enabled = plugspec.enabled

            if self._category is Category.ALL:
                show = True
            elif self._category is Category.ENABLED:
                show = enabled
            elif self._category is Category.DISABLED:
                show = not enabled
            else:
                assert_never(self._category)

            if not show:
                continue

            item_y = sub_height - (num_shown + 1) * plug_line_height
            check = bui.checkboxwidget(
                parent=self._subcontainer,
                text=bui.Lstr(value=classpath),
                autoselect=True,
                value=enabled,
                maxwidth=self._scroll_width - 200,
                position=(10, item_y),
                size=(self._scroll_width - 40, 50),
                on_value_change_call=bui.Call(
                    self._check_value_changed, plugspec
                ),
                textcolor=(
                    (0.8, 0.3, 0.3)
                    if (plugspec.attempted_load and plugspec.plugin is None)
                    else (
                        (0.6, 0.6, 0.6)
                        if plugspec.plugin is None
                        else (0, 1, 0)
                    )
                ),
            )
            # Every plugin gets a button here (it opens our
            # View/Edit/Settings menu), not only ones with a settings ui.
            # noinspection PyUnresolvedReferences
            button = bui.buttonwidget(
                parent=self._subcontainer,
                label=bui.Lstr(resource='mainMenu.settingsText'),
                autoselect=True,
                size=(100, 40),
                position=(sub_width - 130, item_y + 6),
            )
            has_settings = plugin is not None and plugin.has_settings_ui()
            # noinspection PyUnresolvedReferences
            bui.buttonwidget(
                edit=button,
                on_activate_call=bui.Call(
                    self._show_menu,
                    button,
                    plugin.show_settings_ui if has_settings else None,
                    has_settings,
                    classpath,
                ),
            )

            # Allow getting back to back button.
            if num_shown == 0:
                bui.widget(
                    edit=check,
                    up_widget=self._back_button,
                    left_widget=self._back_button,
                    right_widget=button,
                )
                bui.widget(edit=button, up_widget=self._back_button)

            # Make sure we scroll all the way to the end when using
            # keyboard/button nav.
            bui.widget(edit=check, show_buffer_top=40, show_buffer_bottom=40)
            num_shown += 1

        bui.textwidget(
            edit=self._num_plugins_text,
            text=str(num_shown),
        )

        if num_shown == 0:
            bui.textwidget(
                edit=self._no_plugins_installed_text,
                text=bui.Lstr(resource='noPluginsInstalledText'),
            )

    def _show_menu(self, button, settings_call, has_settings, classpath) -> None:
        choices = ['view', 'edit']
        choices_display = [
            bui.Lstr(value='View Code'),
            bui.Lstr(value='Edit Code'),
        ]
        if has_settings:
            choices.append('settings')
            choices_display.append(bui.Lstr(value='Settings'))

        self._popup_type = 'options'
        self._menu_info = [button, settings_call, classpath]
        popup.PopupMenuWindow(
            position=button.get_screen_space_center(),
            choices=choices,
            choices_display=choices_display,
            current_choice='view',
            width=100,
            delegate=self,
            scale=(
                2.3
                if bui.app.ui_v1.uiscale is bui.UIScale.SMALL
                else (
                    1.65
                    if bui.app.ui_v1.uiscale is bui.UIScale.MEDIUM
                    else 1.23
                )
            ),
        )

    @override
    def popup_menu_selected_choice(
        self, popup_window: popup.PopupMenuWindow, choice: str
    ) -> None:
        """Called when a choice is selected in the popup."""
        if self._popup_type == 'category':
            # Let the stock window handle category switching.
            super().popup_menu_selected_choice(popup_window, choice)
        elif self._popup_type == 'options':
            del popup_window  # unused
            if self._menu_info:
                self._handle_menu_choice(
                    self._menu_info[0],
                    self._menu_info[1],
                    self._menu_info[2],
                    choice,
                )

    def _handle_menu_choice(
        self, button, settings_call, classpath: str, mode: str
    ) -> None:
        if mode in ('view', 'edit'):
            # no-op if we don't have control (dead widget, transitioning
            # out, etc).
            if not self.main_window_has_control():
                return
            # API 9: replace ourselves with the editor window; going
            # 'back' from it brings the plugin list back automatically.
            self.main_window_replace(
                EditModWindow(
                    transition='in_right',
                    plugin=classpath.split('.')[0],
                    view_type=mode,
                )
            )
        elif mode == 'settings' and settings_call is not None:
            settings_call(button)


class PluginEditorSettingsWindow(popup.PopupWindow):
    """Small popup for the editor's own settings (theme)."""

    def __init__(self, origin_widget: bui.Widget):
        uiscale = bui.app.ui_v1.uiscale
        s = (
            1.65
            if uiscale is bui.UIScale.SMALL
            else 1.39 if uiscale is bui.UIScale.MEDIUM else 1.67
        )
        width = 400 * s
        height = width * 0.5
        text_scale = 0.7 * s

        # API 9: popups must go through PopupWindow's constructor, which
        # places our root widget in the overlay stack and wires up
        # outside-click/cancel handling (via on_popup_cancel).
        super().__init__(
            position=origin_widget.get_screen_space_center(),
            size=(width, height),
            scale=(
                1.5
                if uiscale is bui.UIScale.SMALL
                else 1.5 if uiscale is bui.UIScale.MEDIUM else 1.0
            ),
        )
        bui.getsound('swish').play()

        bui.textwidget(
            parent=self.root_widget,
            position=(width * 0.49, height * 0.87),
            size=(0, 0),
            h_align='center',
            v_align='center',
            text='Plugin Editor Settings',
            scale=text_scale * 1.25,
            color=bui.app.ui_v1.title_color,
            maxwidth=width * 0.9,
        )

        bui.buttonwidget(
            parent=self.root_widget,
            position=(width * 0.1, height * 0.8),
            size=(60, 60),
            scale=0.8,
            autoselect=True,
            label=bui.charstr(bui.SpecialChar.BACK),
            button_type='backSmall',
            on_activate_call=self._back,
        )

        bui.textwidget(
            parent=self.root_widget,
            position=(width * 0.32, height * 0.5),
            size=(0, 0),
            h_align='center',
            v_align='center',
            text='Theme :',
            scale=text_scale * 1.15,
            color=bui.app.ui_v1.title_color,
        )

        popup.PopupMenu(
            parent=self.root_widget,
            position=(width * 0.42, height * 0.5 - 30),
            button_size=(200.0, 60.0),
            width=100.0,
            choices=[
                'default',
                'dark',
            ],
            choices_display=[
                bui.Lstr(value='Default'),
                bui.Lstr(value='Dark'),
            ],
            current_choice=bui.app.config.get('Plugin Editor Theme', 'default'),
            on_value_change_call=self._set_theme,
        )

    def _set_theme(self, val: str) -> None:
        cfg = bui.app.config
        if cfg.get('Plugin Editor Theme', 'default') != val:
            cfg['Plugin Editor Theme'] = val
            cfg.apply_and_commit()
            bui.screenmessage(
                bui.Lstr(value=f'Editor Theme changed to {val.title()}'),
                color=(0.0, 1.0, 0.0),
            )

    @override
    def on_popup_cancel(self) -> None:
        self._back()

    def _back(self) -> None:
        if not self.root_widget:
            return
        bui.getsound('swish').play()
        bui.containerwidget(edit=self.root_widget, transition='out_scale')


# ba_meta export babase.Plugin
class ByVishuuu(ba.Plugin):
    """A plugin to edit plugins."""

    def __init__(self) -> None:
        plugs.PluginWindow = Plugin_Window

    @override
    def has_settings_ui(self) -> bool:
        return True

    @override
    def show_settings_ui(self, source_widget: bui.Widget | None) -> None:
        if source_widget is None:
            return
        PluginEditorSettingsWindow(source_widget)
