# -*- coding: utf-8 -*-
from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QListWidget, QListWidgetItem, 
                             QLineEdit, QPushButton, QLabel, QMessageBox, 
                             QInputDialog, QFrame, QSplitter, QTabWidget,
                             QGroupBox, QTreeWidgetItem)
from PyQt5.QtCore import Qt, QDate
from PyQt5.QtGui import QKeySequence, QColor
from PyQt5.QtWidgets import QShortcut

from database import TaskDatabase
from styles import VS_CODE_DARK_STYLE
from widgets import (DraggableListWidget, FolderTreeWidget, CustomCalendar, 
                    GraphView)
from dialogs import DescriptionDialog, FolderDescriptionDialog
from utils import AutoCloseMessageBox


class TaskManager(QMainWindow):
    def __init__(self):
        super().__init__()
        self.db = TaskDatabase()
        self.current_folder_id = None
        self.selected_date = QDate.currentDate().addDays(1)  # Tomorrow by default
        self.init_ui()
        self.load_data()
        self.setup_shortcuts()
        
    def init_ui(self):
        self.setWindowTitle('Task Manager')
        self.setGeometry(100, 100, 1400, 800)
        self.setStyleSheet(VS_CODE_DARK_STYLE)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        
        # Main splitter
        main_splitter = QSplitter(Qt.Horizontal)
        
        # Left panel - Tasks
        left_panel = self.create_left_panel()
        main_splitter.addWidget(left_panel)
        
        # Center panel - Folders with tabs
        center_panel = self.create_center_panel()
        main_splitter.addWidget(center_panel)
        
        # Right panel - Calendar
        right_panel = self.create_right_panel()
        main_splitter.addWidget(right_panel)
        
        main_splitter.setSizes([400, 500, 500])
        main_layout.addWidget(main_splitter)
        
    def create_left_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)
        
        # All Tasks section
        tasks_group = QGroupBox("All Tasks")
        tasks_layout = QVBoxLayout(tasks_group)
        
        self.task_input = QLineEdit()
        self.task_input.setPlaceholderText("Enter new task...")
        self.task_input.returnPressed.connect(self.add_task)
        tasks_layout.addWidget(self.task_input)
        
        task_type_layout = QHBoxLayout()
        self.single_task_btn = QPushButton("Single")
        self.single_task_btn.setProperty("cssClass", "secondary")
        self.single_task_btn.clicked.connect(lambda: self.add_task_with_type('single'))
        self.recurring_task_btn = QPushButton("Recurring")
        self.recurring_task_btn.setProperty("cssClass", "secondary")
        self.recurring_task_btn.clicked.connect(lambda: self.add_task_with_type('recurring'))
        
        task_type_layout.addWidget(self.single_task_btn)
        task_type_layout.addWidget(self.recurring_task_btn)
        tasks_layout.addLayout(task_type_layout)
        
        self.tasks_list = DraggableListWidget()
        self.tasks_list.setDragDropMode(QListWidget.DragOnly)
        self.tasks_list.itemDoubleClicked.connect(self.show_task_details)
        tasks_layout.addWidget(self.tasks_list)
        
        task_buttons_layout = QHBoxLayout()
        delete_btn = QPushButton("Delete")
        delete_btn.setProperty("cssClass", "secondary")
        delete_btn.clicked.connect(self.delete_task)
        rename_btn = QPushButton("Rename")
        rename_btn.setProperty("cssClass", "secondary")
        rename_btn.clicked.connect(self.rename_selected_task)
        
        task_buttons_layout.addWidget(delete_btn)
        task_buttons_layout.addWidget(rename_btn)
        tasks_layout.addLayout(task_buttons_layout)
        
        layout.addWidget(tasks_group)
        
        # Completed Tasks section
        completed_group = QGroupBox("Completed Tasks")
        completed_layout = QVBoxLayout(completed_group)
        
        self.completed_tasks_list = QListWidget()
        self.completed_tasks_list.itemDoubleClicked.connect(self.restore_completed_task)
        completed_layout.addWidget(self.completed_tasks_list)
        
        layout.addWidget(completed_group)
        
        return panel
        
    def create_center_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)
        
        # Folder tabs
        self.folder_tabs = QTabWidget()
        
        # Folders tab
        folders_tab = QWidget()
        folders_layout = QVBoxLayout(folders_tab)
        folders_layout.setContentsMargins(5, 5, 5, 5)
        folders_layout.setSpacing(5)
        
        folder_buttons_layout = QHBoxLayout()
        create_folder_btn = QPushButton("New Folder")
        create_folder_btn.clicked.connect(self.create_folder)
        create_subfolder_btn = QPushButton("New Subfolder")
        create_subfolder_btn.setProperty("cssClass", "secondary")
        create_subfolder_btn.clicked.connect(self.create_subfolder)
        delete_folder_btn = QPushButton("Delete Folder")
        delete_folder_btn.setProperty("cssClass", "secondary")
        delete_folder_btn.clicked.connect(self.delete_folder)
        
        folder_buttons_layout.addWidget(create_folder_btn)
        folder_buttons_layout.addWidget(create_subfolder_btn)
        folder_buttons_layout.addWidget(delete_folder_btn)
        folders_layout.addLayout(folder_buttons_layout)
        
        # Add folder description button
        folder_desc_btn = QPushButton("Folder Description")
        folder_desc_btn.setProperty("cssClass", "secondary")
        folder_desc_btn.clicked.connect(self.show_folder_description)
        folders_layout.addWidget(folder_desc_btn)
        
        self.folders_tree = FolderTreeWidget()
        self.folders_tree.itemClicked.connect(self.on_folder_selected)
        folders_layout.addWidget(self.folders_tree)
        
        self.folder_tasks_label = QLabel("Select a folder to view tasks")
        folders_layout.addWidget(self.folder_tasks_label)
        
        folder_tasks_buttons_layout = QHBoxLayout()
        self.add_to_folder_btn = QPushButton("Add Task")
        self.add_to_folder_btn.setProperty("cssClass", "secondary")
        self.add_to_folder_btn.clicked.connect(self.add_selected_task_to_folder)
        self.add_to_folder_btn.setEnabled(False)
        
        self.remove_from_folder_btn = QPushButton("Remove Task")
        self.remove_from_folder_btn.setProperty("cssClass", "secondary")
        self.remove_from_folder_btn.clicked.connect(self.remove_selected_task_from_folder)
        self.remove_from_folder_btn.setEnabled(False)
        
        folder_tasks_buttons_layout.addWidget(self.add_to_folder_btn)
        folder_tasks_buttons_layout.addWidget(self.remove_from_folder_btn)
        folders_layout.addLayout(folder_tasks_buttons_layout)
        
        self.folder_tasks_list = DraggableListWidget()
        self.folder_tasks_list.setAcceptDrops(True)
        self.folder_tasks_list.setDragDropMode(QListWidget.DropOnly)
        self.folder_tasks_list.itemSelectionChanged.connect(self.on_folder_task_selected)
        self.folder_tasks_list.itemDoubleClicked.connect(self.show_task_details)
        folders_layout.addWidget(self.folder_tasks_list)
        
        save_folder_btn = QPushButton("Save Folder")
        save_folder_btn.clicked.connect(self.save_folder_tasks)
        folders_layout.addWidget(save_folder_btn)
        
        # Graph tab
        graph_tab = GraphView(self.db)
        
        self.folder_tabs.addTab(folders_tab, "Folders")
        self.folder_tabs.addTab(graph_tab, "Graph View")
        
        layout.addWidget(self.folder_tabs)
        
        return panel
        
    def create_right_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)
        
        # Calendar section
        calendar_group = QGroupBox("Calendar")
        calendar_layout = QVBoxLayout(calendar_group)
        
        self.calendar = CustomCalendar(self.db)
        self.calendar.setGridVisible(True)
        self.calendar.clicked.connect(self.on_date_selected)
        calendar_layout.addWidget(self.calendar)
        
        # Set tomorrow as default selected date
        tomorrow = QDate.currentDate().addDays(1)
        self.calendar.setSelectedDate(tomorrow)
        self.selected_date = tomorrow
        self.date_tasks_label = QLabel(f"Tasks for {tomorrow.toString('dd.MM.yyyy')}:")
        calendar_layout.addWidget(self.date_tasks_label)
        
        calendar_buttons_layout = QHBoxLayout()
        self.add_to_date_btn = QPushButton("Add Task")
        self.add_to_date_btn.setProperty("cssClass", "secondary")
        self.add_to_date_btn.clicked.connect(self.add_selected_task_to_date)
        self.add_to_date_btn.setEnabled(True)
        
        self.remove_from_date_btn = QPushButton("Remove Task")
        self.remove_from_date_btn.setProperty("cssClass", "secondary")
        self.remove_from_date_btn.clicked.connect(self.remove_selected_task_from_date)
        self.remove_from_date_btn.setEnabled(False)
        
        self.complete_task_btn = QPushButton("Complete")
        self.complete_task_btn.clicked.connect(self.mark_task_completed)
        self.complete_task_btn.setEnabled(False)
        
        calendar_buttons_layout.addWidget(self.add_to_date_btn)
        calendar_buttons_layout.addWidget(self.remove_from_date_btn)
        calendar_buttons_layout.addWidget(self.complete_task_btn)
        calendar_layout.addLayout(calendar_buttons_layout)
        
        self.date_tasks_list = DraggableListWidget()
        self.date_tasks_list.setAcceptDrops(True)
        self.date_tasks_list.setDragDropMode(QListWidget.DropOnly)
        self.date_tasks_list.itemSelectionChanged.connect(self.on_date_task_selected)
        self.date_tasks_list.itemDoubleClicked.connect(self.show_task_details)
        calendar_layout.addWidget(self.date_tasks_list)
        
        save_date_btn = QPushButton("Save Date")
        save_date_btn.clicked.connect(self.save_date_tasks)
        calendar_layout.addWidget(save_date_btn)
        
        layout.addWidget(calendar_group)
        
        return panel
        
    def setup_shortcuts(self):
        self.minimize_shortcut = QShortcut(QKeySequence("Alt+O"), self)
        self.minimize_shortcut.activated.connect(self.toggle_minimize)
        
        self.show_shortcut = QShortcut(QKeySequence("Alt+L"), self)
        self.show_shortcut.activated.connect(self.toggle_show)
        
    def toggle_minimize(self):
        if self.isMinimized():
            self.showNormal()
        else:
            self.showMinimized()
            
    def toggle_show(self):
        if self.isHidden():
            self.show()
        self.raise_()
        self.activateWindow()
            
    def load_data(self):
        self.load_tasks()
        self.load_folders_tree()
        self.load_completed_tasks()
        self.calendar.update_dates()
        self.show_date_tasks(self.selected_date.toString("yyyy-MM-dd"))
            
    def add_task(self):
        self.add_task_with_type('single')
        
    def add_task_with_type(self, task_type):
        task_text = self.task_input.text().strip()
        if task_text:
            task_id = self.db.add_task(task_text, "", task_type)
            self.add_task_to_list(self.tasks_list, task_id, task_text, task_type)
            self.task_input.clear()
            self.update_task_colors()
            
    def delete_task(self):
        current_item = self.tasks_list.currentItem()
        if current_item:
            task_id = current_item.data(Qt.UserRole)
            self.db.delete_task(task_id)
            self.tasks_list.takeItem(self.tasks_list.row(current_item))
            
    def restore_completed_task(self, item):
        task_id = item.data(Qt.UserRole)
        task_text = item.data(Qt.UserRole + 1)
        task_description = item.data(Qt.UserRole + 2)
        task_type = item.data(Qt.UserRole + 3)
        
        try:
            self.db.restore_task_from_completed(task_id, task_text, task_description, task_type)
            self.add_task_to_list(self.tasks_list, task_id, task_text, task_type)
            self.completed_tasks_list.takeItem(self.completed_tasks_list.row(item))
            self.show_auto_message("Task restored from completed!")
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to restore task: {str(e)}")
            
    def rename_selected_task(self):
        current_item = self.tasks_list.currentItem()
        if current_item:
            self.rename_task(current_item)
            
    def rename_task(self, item):
        old_text = item.text()
        new_text, ok = QInputDialog.getText(self, 'Rename Task', 'Enter new task text:', text=old_text)
        if ok and new_text and new_text != old_text:
            task_id = item.data(Qt.UserRole)
            self.db.update_task(task_id, new_text)
            item.setText(new_text)
            
    def show_task_details(self, item):
        task_id = item.data(Qt.UserRole)
        tasks = self.db.get_all_tasks()
        description = ""
        for tid, text, desc, task_type in tasks:
            if tid == task_id:
                description = desc
                break
        
        dialog = DescriptionDialog(item.text(), description, task_id, self.db, self)
        dialog.exec_()
        self.load_data()  # Reload to reflect any changes
            
    def show_folder_description(self):
        current_item = self.folders_tree.currentItem()
        if not current_item:
            self.show_auto_message("Please select a folder first")
            return
            
        folder_id = current_item.data(0, Qt.UserRole)
        folder_name = current_item.text(0)
        description = self.db.get_folder_description(folder_id)
        
        dialog = FolderDescriptionDialog(folder_name, description, folder_id, self.db, self)
        dialog.exec_()
            
    def create_folder(self):
        folder_name, ok = QInputDialog.getText(self, 'Create Folder', 'Enter folder name:')
        if ok and folder_name:
            folder_id = self.db.add_folder(folder_name)
            self.load_folders_tree()
            
    def create_subfolder(self):
        current_item = self.folders_tree.currentItem()
        if not current_item:
            self.show_auto_message("Please select a parent folder first")
            return
            
        parent_id = current_item.data(0, Qt.UserRole)
        folder_name, ok = QInputDialog.getText(self, 'Create Subfolder', 'Enter subfolder name:')
        if ok and folder_name:
            folder_id = self.db.add_folder(folder_name, parent_id)
            self.load_folders_tree()
            
    def delete_folder(self):
        current_item = self.folders_tree.currentItem()
        if not current_item:
            self.show_auto_message("Please select a folder to delete")
            return
            
        folder_id = current_item.data(0, Qt.UserRole)
        folder_name = current_item.text(0)
        
        reply = QMessageBox.question(self, 'Delete Folder', 
                                   f'Are you sure you want to delete folder "{folder_name}" and all its contents?',
                                   QMessageBox.Yes | QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            try:
                self.db.delete_folder(folder_id)
                self.load_folders_tree()
                self.show_auto_message("Folder deleted successfully!")
            except Exception as e:
                QMessageBox.warning(self, "Error", f"Failed to delete folder: {str(e)}")
            
    def load_folders_tree(self):
        self.folders_tree.clear()
        
        def add_folders_to_tree(parent_item, parent_id=0):
            folders = self.db.get_subfolders(parent_id)
            for folder_id, folder_name, folder_parent_id in folders:
                folder_item = QTreeWidgetItem(parent_item, [folder_name])
                folder_item.setData(0, Qt.UserRole, folder_id)
                add_folders_to_tree(folder_item, folder_id)
        
        add_folders_to_tree(self.folders_tree)
        self.folders_tree.expandAll()
            
    def on_folder_selected(self, item):
        folder_id = item.data(0, Qt.UserRole)
        folder_name = item.text(0)
        self.current_folder_id = folder_id
        self.folder_tasks_label.setText(f"Tasks in folder '{folder_name}':")
        self.add_to_folder_btn.setEnabled(True)
        self.show_folder_tasks(folder_id)
            
    def on_folder_task_selected(self):
        self.remove_from_folder_btn.setEnabled(bool(self.folder_tasks_list.currentItem()))
            
    def show_folder_tasks(self, folder_id):
        self.folder_tasks_list.clear()
        tasks = self.db.get_tasks_in_folder(folder_id)
        for task_id, task_text, description, task_type in tasks:
            item = self.add_task_to_list(self.folder_tasks_list, task_id, task_text, task_type)
            self.update_item_color(item, task_id)
            
    def add_selected_task_to_folder(self):
        if not self.current_folder_id:
            self.show_auto_message("No folder selected")
            return
            
        current_task_item = self.tasks_list.currentItem()
        if not current_task_item:
            self.show_auto_message("No task selected")
            return
            
        task_id = current_task_item.data(Qt.UserRole)
        task_text = current_task_item.text()
        task_type = current_task_item.data(Qt.UserRole + 1)
        
        item = self.add_task_to_list(self.folder_tasks_list, task_id, task_text, task_type)
        self.update_item_color(item, task_id)
        self.show_auto_message("Task added to folder list! Don't forget to Save.")
        
    def remove_selected_task_from_folder(self):
        if not self.current_folder_id:
            return
            
        current_item = self.folder_tasks_list.currentItem()
        if current_item:
            task_id = current_item.data(Qt.UserRole)
            self.db.remove_task_from_folder(task_id, self.current_folder_id)
            self.folder_tasks_list.takeItem(self.folder_tasks_list.row(current_item))
            self.show_auto_message("Task removed from folder!")
    
    def save_folder_tasks(self):
        if not self.current_folder_id:
            self.show_auto_message("No folder selected")
            return
            
        folder_task_ids = []
        for i in range(self.folder_tasks_list.count()):
            item = self.folder_tasks_list.item(i)
            folder_task_ids.append(item.data(Qt.UserRole))
        
        try:
            self.db.save_folder_tasks(self.current_folder_id, folder_task_ids)
            self.show_auto_message("Folder tasks saved successfully!")
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to save folder tasks: {str(e)}")
    
    def on_date_selected(self, date):
        self.selected_date = date
        date_str = date.toString("yyyy-MM-dd")
        self.date_tasks_label.setText(f"Tasks for {date.toString('dd.MM.yyyy')}:")
        self.add_to_date_btn.setEnabled(True)
        self.show_date_tasks(date_str)
            
    def on_date_task_selected(self):
        has_selection = bool(self.date_tasks_list.currentItem())
        self.remove_from_date_btn.setEnabled(has_selection)
        self.complete_task_btn.setEnabled(has_selection)
            
    def show_date_tasks(self, date_str):
        self.date_tasks_list.clear()
        tasks = self.db.get_tasks_by_date(date_str)
        for task_id, task_text, description, task_type, completed in tasks:
            item = self.add_task_to_list(self.date_tasks_list, task_id, task_text, task_type)
            if completed:
                item.setBackground(QColor(76, 175, 80))  # Green for completed
            else:
                item.setBackground(QColor(255, 193, 7))  # Yellow for in progress
            
    def add_selected_task_to_date(self):
        if not self.selected_date:
            self.show_auto_message("No date selected")
            return
            
        current_task_item = self.tasks_list.currentItem()
        if not current_task_item:
            self.show_auto_message("No task selected")
            return
            
        task_id = current_task_item.data(Qt.UserRole)
        task_text = current_task_item.text()
        task_type = current_task_item.data(Qt.UserRole + 1)
        
        item = self.add_task_to_list(self.date_tasks_list, task_id, task_text, task_type)
        self.update_item_color(item, task_id)
        self.show_auto_message("Task added to date list! Don't forget to Save.")
        
    def remove_selected_task_from_date(self):
        if not self.selected_date:
            return
            
        current_item = self.date_tasks_list.currentItem()
        if current_item:
            self.date_tasks_list.takeItem(self.date_tasks_list.row(current_item))
            self.show_auto_message("Task removed from date list! Don't forget to Save.")
            
    def save_date_tasks(self):
        if not self.selected_date:
            self.show_auto_message("No date selected")
            return
            
        date_str = self.selected_date.toString("yyyy-MM-dd")
        task_ids = []
        for i in range(self.date_tasks_list.count()):
            item = self.date_tasks_list.item(i)
            task_ids.append(item.data(Qt.UserRole))
        
        try:
            self.db.save_date_tasks(date_str, task_ids)
            self.calendar.update_dates()
            self.update_task_colors()
            self.show_auto_message("Date tasks saved successfully!")
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to save date tasks: {str(e)}")
            
    def mark_task_completed(self):
        if not self.selected_date:
            return
            
        current_item = self.date_tasks_list.currentItem()
        if current_item:
            task_id = current_item.data(Qt.UserRole)
            date_str = self.selected_date.toString("yyyy-MM-dd")
            
            try:
                self.db.mark_task_completed(task_id, date_str)
                self.date_tasks_list.takeItem(self.date_tasks_list.row(current_item))
                
                tasks = self.db.get_all_tasks()
                task_exists = any(tid == task_id for tid, _, _, _ in tasks)
                if not task_exists:
                    for i in range(self.tasks_list.count()):
                        item = self.tasks_list.item(i)
                        if item.data(Qt.UserRole) == task_id:
                            self.tasks_list.takeItem(i)
                            break
                
                self.load_completed_tasks()
                self.calendar.update_dates()
                self.update_task_colors()
                self.show_auto_message("Task marked as completed!")
            except Exception as e:
                QMessageBox.warning(self, "Error", f"Failed to mark task as completed: {str(e)}")
            
    def update_task_colors(self):
        for i in range(self.tasks_list.count()):
            item = self.tasks_list.item(i)
            task_id = item.data(Qt.UserRole)
            self.update_item_color(item, task_id)
            
    def update_item_color(self, item, task_id):
        status = self.db.get_task_status(task_id)
        
        if status == "unassigned" or status == "overdue":
            item.setBackground(QColor(244, 67, 54))  # Red
        elif status == "assigned":
            item.setBackground(QColor(255, 193, 7))  # Yellow
        elif status == "completed":
            item.setBackground(QColor(76, 175, 80))  # Green
            
    def load_completed_tasks(self):
        self.completed_tasks_list.clear()
        completed_tasks = self.db.get_completed_tasks()
        
        current_date = ""
        for task_id, task_text, task_description, task_type, completed_date in completed_tasks:
            if completed_date != current_date:
                current_date = completed_date
                date_item = QListWidgetItem(f"{{{completed_date}}}")
                date_item.setBackground(QColor(66, 66, 66))
                date_item.setFlags(date_item.flags() & ~Qt.ItemIsSelectable)
                self.completed_tasks_list.addItem(date_item)
            
            task_item = QListWidgetItem(f"  {task_text}")
            task_item.setData(Qt.UserRole, task_id)
            task_item.setData(Qt.UserRole + 1, task_text)
            task_item.setData(Qt.UserRole + 2, task_description)
            task_item.setData(Qt.UserRole + 3, task_type)
            task_item.setBackground(QColor(76, 175, 80))
            self.completed_tasks_list.addItem(task_item)
            
    def load_tasks(self):
        self.tasks_list.clear()
        tasks = self.db.get_all_tasks()
        for task_id, task_text, description, task_type in tasks:
            item = self.add_task_to_list(self.tasks_list, task_id, task_text, task_type)
            self.update_item_color(item, task_id)
            
    def add_task_to_list(self, list_widget, task_id, task_text, task_type):
        item = QListWidgetItem(task_text)
        item.setData(Qt.UserRole, task_id)
        item.setData(Qt.UserRole + 1, task_type)
        
        if task_type == 'single':
            item.setText(f"📌 {task_text}")
        else:
            item.setText(f"🔄 {task_text}")
            
        list_widget.addItem(item)
        return item

    def show_auto_message(self, message):
        msg = AutoCloseMessageBox(message, self)
        msg.exec_()