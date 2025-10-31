"""Source picker dialog for audio sources and applications."""

from gi.repository import Gtk, GLib
from typing import Optional, Tuple, List


class SourcePickerDialog:
    """Dialog for selecting audio sources or applications."""
    
    @staticmethod
    def show(
        parent_window: Gtk.Window,
        sources: List[Tuple[str, str]],
        app_sources: List[Tuple[str, str]]
    ) -> Optional[Tuple[str, str]]:
        """Show source picker dialog with two columns.
        
        Args:
            parent_window: Parent window for the dialog
            sources: List of (index, name) tuples for hardware sources
            app_sources: List of (index, name) tuples for application sources
            
        Returns:
            Tuple of (selection_type, value) where:
            - selection_type is 'source' or 'app'
            - value is the source name or app index
            Returns None if cancelled.
        """
        dialog = Gtk.Dialog(
            title="Select Audio Source",
            transient_for=parent_window,
            modal=True
        )
        dialog.add_buttons("Cancel", Gtk.ResponseType.CANCEL, "Select", Gtk.ResponseType.OK)
        dialog.set_default_size(700, 400)
        
        box = dialog.get_content_area()
        box.set_spacing(6)
        box.set_margin_top(6)
        box.set_margin_bottom(6)
        box.set_margin_start(6)
        box.set_margin_end(6)
        
        label = Gtk.Label(label="Select an audio source or application:")
        box.append(label)
        
        # Create a horizontal box for two columns
        hbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        hbox.set_hexpand(True)
        hbox.set_vexpand(True)
        
        # Left column: Audio Sources
        left_vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        left_vbox.set_hexpand(True)
        
        source_label = Gtk.Label(label="<b>Audio Sources (Hardware)</b>")
        source_label.set_use_markup(True)
        left_vbox.append(source_label)
        
        scrolled_sources = Gtk.ScrolledWindow()
        scrolled_sources.set_vexpand(True)
        scrolled_sources.set_hexpand(True)
        
        listbox_sources = Gtk.ListBox()
        listbox_sources.set_selection_mode(Gtk.SelectionMode.SINGLE)
        scrolled_sources.set_child(listbox_sources)
        
        # Populate with sources
        for idx, name in sources:
            row = Gtk.ListBoxRow()
            lbl = Gtk.Label(label=f"{name}", xalign=0)
            lbl.set_margin_top(6)
            lbl.set_margin_bottom(6)
            lbl.set_margin_start(8)
            lbl.set_margin_end(8)
            lbl.set_wrap(True)
            row.set_child(lbl)
            row.source_name = name
            row.source_type = 'source'
            listbox_sources.append(row)
        
        left_vbox.append(scrolled_sources)
        
        # Right column: Applications
        right_vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        right_vbox.set_hexpand(True)
        
        app_label = Gtk.Label(label="<b>Playing Applications</b>")
        app_label.set_use_markup(True)
        right_vbox.append(app_label)
        
        scrolled_apps = Gtk.ScrolledWindow()
        scrolled_apps.set_vexpand(True)
        scrolled_apps.set_hexpand(True)
        
        listbox_apps = Gtk.ListBox()
        listbox_apps.set_selection_mode(Gtk.SelectionMode.SINGLE)
        scrolled_apps.set_child(listbox_apps)
        
        # Populate with app sources
        for idx, name in app_sources:
            row = Gtk.ListBoxRow()
            lbl = Gtk.Label(label=f"{name}", xalign=0)
            lbl.set_margin_top(6)
            lbl.set_margin_bottom(6)
            lbl.set_margin_start(8)
            lbl.set_margin_end(8)
            lbl.set_wrap(True)
            row.set_child(lbl)
            row.app_index = idx
            row.app_name = name
            row.source_type = 'app'
            listbox_apps.append(row)
        
        right_vbox.append(scrolled_apps)
        
        # Add columns to horizontal box
        hbox.append(left_vbox)
        hbox.append(right_vbox)
        box.append(hbox)
        
        # Track which listbox has a selection
        selected_result = None
        
        def on_sources_selected(listbox, row):
            if row:
                listbox_apps.unselect_all()
        
        def on_apps_selected(listbox, row):
            if row:
                listbox_sources.unselect_all()
        
        listbox_sources.connect("row-selected", on_sources_selected)
        listbox_apps.connect("row-selected", on_apps_selected)
        
        # Select the first app if available, otherwise first source
        if app_sources:
            listbox_apps.select_row(listbox_apps.get_row_at_index(0))
        elif sources:
            listbox_sources.select_row(listbox_sources.get_row_at_index(0))
        
        def _on_dialog_response(dlg, response):
            nonlocal selected_result
            if response == Gtk.ResponseType.OK:
                # Check which listbox has selection
                row_sources = listbox_sources.get_selected_row()
                row_apps = listbox_apps.get_selected_row()
                
                if row_sources:
                    selected_result = ('source', row_sources.source_name)
                elif row_apps:
                    selected_result = ('app', row_apps.app_index)
            dlg.destroy()
        
        dialog.connect("response", _on_dialog_response)
        dialog.show()
        
        loop = GLib.MainLoop()
        
        def _on_close(d, r):
            loop.quit()
        
        dialog.connect("response", _on_close)
        loop.run()
        
        return selected_result
