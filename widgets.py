# widgets.py
from PyQt5.QtWidgets import (QListWidget, QTreeWidget, QCalendarWidget, 
                             QWidget, QDialog, QVBoxLayout, QLabel, QTreeWidgetItem,
                             QPushButton, QHBoxLayout, QMessageBox, QListWidgetItem)
from PyQt5.QtCore import Qt, QDate, QTimer, QPoint, QPointF
from PyQt5.QtGui import QPainter, QColor, QFont, QPen, QBrush, QMouseEvent
import math

from utils import AutoCloseMessageBox


class DraggableListWidget(QListWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(True)
        self.setSelectionMode(QListWidget.SingleSelection)


class FolderTreeWidget(QTreeWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setHeaderLabel("Folders")
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(True)


class GraphView(QWidget):
    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.setMinimumSize(800, 600)
        self.nodes = []
        self.edges = []
        self.scale = 1.0
        self.offset = QPointF(0, 0)
        self.last_mouse_pos = QPoint()
        self.dragging = False
        self.init_ui()
        
    def init_ui(self):
        # Zoom buttons
        self.zoom_in_btn = QPushButton("+", self)
        self.zoom_out_btn = QPushButton("-", self)
        self.zoom_in_btn.setFixedSize(30, 30)
        self.zoom_out_btn.setFixedSize(30, 30)
        self.zoom_in_btn.move(10, 10)
        self.zoom_out_btn.move(10, 50)
        
        self.zoom_in_btn.clicked.connect(self.zoom_in)
        self.zoom_out_btn.clicked.connect(self.zoom_out)
        
        # Reset view button
        self.reset_btn = QPushButton("Reset", self)
        self.reset_btn.setFixedSize(50, 30)
        self.reset_btn.move(10, 90)
        self.reset_btn.clicked.connect(self.reset_view)
        
    def zoom_in(self):
        self.scale *= 1.2
        self.update()
        
    def zoom_out(self):
        self.scale /= 1.2
        self.update()
        
    def reset_view(self):
        self.scale = 1.0
        self.offset = QPointF(0, 0)
        self.update()
        
    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton:
            self.last_mouse_pos = event.pos()
            self.dragging = True
            
            # Check if clicked on a node
            pos = self.mapToScene(event.pos())
            for node in self.nodes:
                node_pos = QPointF(node["x"], node["y"])
                distance = math.sqrt((pos.x() - node_pos.x())**2 + (pos.y() - node_pos.y())**2)
                
                radius = 25 if node["type"] == "root" else 20 if node["type"] == "folder" else 15
                if distance <= radius * self.scale:
                    self.on_node_clicked(node)
                    break
                    
        super().mousePressEvent(event)
        
    def mouseMoveEvent(self, event: QMouseEvent):
        if self.dragging and event.buttons() & Qt.LeftButton:
            delta = event.pos() - self.last_mouse_pos
            self.offset += QPointF(delta.x() / self.scale, delta.y() / self.scale)
            self.last_mouse_pos = event.pos()
            self.update()
        super().mouseMoveEvent(event)
        
    def mouseReleaseEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton:
            self.dragging = False
        super().mouseReleaseEvent(event)
        
    def mapToScene(self, point):
        return QPointF(
            (point.x() - self.width() / 2) / self.scale - self.offset.x(),
            (point.y() - self.height() / 2) / self.scale - self.offset.y()
        )
        
    def on_node_clicked(self, node):
        if node["type"] == "folder":
            self.show_folder_contents(node["id"])
        elif node["type"] == "task" or node["type"] == "unassigned":
            self.show_task_details(node["id"])
            
    def show_folder_contents(self, folder_id):
        folder_id = int(folder_id.replace("folder_", ""))
        tasks = self.db.get_tasks_in_folder(folder_id)
        
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Folder Contents")
        dialog.setGeometry(300, 300, 400, 300)
        dialog.setStyleSheet("""
            QDialog {
                background-color: #1e1e1e;
                color: #d4d4d4;
            }
            QListWidget {
                background-color: #252526;
                color: #cccccc;
                border: 1px solid #3e3e42;
            }
            QPushButton {
                background-color: #0e639c;
                color: #ffffff;
                border: 1px solid #007acc;
                padding: 8px;
            }
        """)
        
        layout = QVBoxLayout()
        list_widget = QListWidget()
        
        if tasks:
            for task_id, task_text, description, task_type in tasks:
                item_text = f"📌 {task_text}" if task_type == 'single' else f"🔄 {task_text}"
                item = QListWidgetItem(item_text)
                item.setData(Qt.UserRole, task_id)
                list_widget.addItem(item)
        else:
            list_widget.addItem("No tasks in this folder")
            
        layout.addWidget(list_widget)
        
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(dialog.accept)
        layout.addWidget(close_btn)
        
        dialog.setLayout(layout)
        dialog.exec_()
        
    def show_task_details(self, task_id):
        task_id = int(task_id.replace("task_", ""))
        tasks = self.db.get_all_tasks()
        description = ""
        task_text = ""
        
        for tid, text, desc, task_type in tasks:
            if tid == task_id:
                description = desc
                task_text = text
                break
        
        # Import here to avoid circular import
        from dialogs import DescriptionDialog
        dialog = DescriptionDialog(task_text, description, task_id, self.db, self)
        dialog.exec_()
        
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillRect(self.rect(), QColor(30, 30, 30))
        
        # Apply transformation
        painter.translate(self.width() / 2, self.height() / 2)
        painter.scale(self.scale, self.scale)
        painter.translate(self.offset.x(), self.offset.y())
        
        # Draw title
        painter.setPen(QColor(204, 204, 204))
        painter.setFont(QFont("Segoe UI", 16, QFont.Bold))
        painter.drawText(-200, -280, "Task Hierarchy Graph")
        
        # Draw info text
        painter.setFont(QFont("Segoe UI", 11))
        painter.drawText(-200, -250, "Visual representation of tasks and folders hierarchy")
        
        # Draw legend
        legend_y = -220
        painter.setFont(QFont("Segoe UI", 10))
        
        # Root legend
        painter.setBrush(QColor(0, 122, 204))
        painter.drawEllipse(-190, legend_y, 12, 12)
        painter.setPen(QColor(204, 204, 204))
        painter.drawText(-170, legend_y + 10, "Root")
        
        # Folder legend
        painter.setBrush(QColor(86, 156, 214))
        painter.drawEllipse(-110, legend_y, 12, 12)
        painter.setPen(QColor(204, 204, 204))
        painter.drawText(-90, legend_y + 10, "Folder")
        
        # Task legend
        painter.setBrush(QColor(78, 201, 176))
        painter.drawEllipse(-30, legend_y, 12, 12)
        painter.setPen(QColor(204, 204, 204))
        painter.drawText(-10, legend_y + 10, "Task")
        
        # Unassigned task legend
        painter.setBrush(QColor(255, 193, 7))
        painter.drawEllipse(70, legend_y, 12, 12)
        painter.setPen(QColor(204, 204, 204))
        painter.drawText(90, legend_y + 10, "Unassigned")
        
        # Generate graph data
        self.generate_graph_data()
        
        if not self.nodes:
            painter.setPen(QColor(102, 102, 102))
            painter.setFont(QFont("Segoe UI", 12))
            painter.drawText(-100, 0, "No tasks or folders to display")
            return
        
        # Draw edges
        painter.setPen(QPen(QColor(86, 156, 214, 180), 1.5))
        for start_id, end_id in self.edges:
            start_node = next((n for n in self.nodes if n["id"] == start_id), None)
            end_node = next((n for n in self.nodes if n["id"] == end_id), None)
            
            if start_node and end_node:
                painter.drawLine(int(start_node["x"]), int(start_node["y"]), 
                               int(end_node["x"]), int(end_node["y"]))
        
        # Draw nodes
        for node in self.nodes:
            if node["type"] == "root":
                color = QColor(0, 122, 204)
                radius = 25
            elif node["type"] == "folder":
                color = QColor(86, 156, 214)
                radius = 20
            elif node["type"] == "task":
                color = QColor(78, 201, 176)
                radius = 15
            else:  # unassigned task
                color = QColor(255, 193, 7)
                radius = 15
            
            # Draw node circle
            painter.setBrush(color)
            painter.setPen(QPen(QColor(255, 255, 255), 2))
            painter.drawEllipse(int(node["x"] - radius), int(node["y"] - radius), 
                              radius * 2, radius * 2)
            
            # Draw node text
            painter.setPen(QColor(255, 255, 255))
            font = QFont("Segoe UI", 9 if node["type"] == "task" else 10)
            font.setBold(node["type"] != "task")
            painter.setFont(font)
            
            text = node["text"]
            text_rect = painter.boundingRect(0, 0, 200, 50, Qt.AlignCenter, text)
            painter.drawText(int(node["x"] - 100), int(node["y"] + radius + 20), 200, 50, 
                           Qt.AlignCenter | Qt.TextWordWrap, text)
    
    def generate_graph_data(self):
        self.nodes.clear()
        self.edges.clear()
        
        # Add root node in the center
        root_node = {"id": "root", "text": "TASKS", "x": 0, "y": 0, "type": "root"}
        self.nodes.append(root_node)
        
        # Get all data
        folders = self.db.get_all_folders()
        all_tasks = self.db.get_all_tasks()
        unassigned_tasks = self.db.get_tasks_without_folders()
        
        # Position top-level folders around root
        top_folders = [f for f in folders if f[2] == 0]  # parent_id = 0
        if top_folders:
            angle_step = 2 * math.pi / len(top_folders)
            radius = 200
            
            for i, (folder_id, folder_name, parent_id) in enumerate(top_folders):
                angle = i * angle_step
                x = radius * math.cos(angle)
                y = radius * math.sin(angle)
                
                folder_node = {"id": f"folder_{folder_id}", "text": folder_name, 
                              "x": x, "y": y, "type": "folder"}
                self.nodes.append(folder_node)
                self.edges.append(("root", f"folder_{folder_id}"))
                
                # Add subfolders and tasks recursively
                self.add_folder_hierarchy(folder_id, x, y, radius)
        
        # Add unassigned tasks
        if unassigned_tasks:
            unassigned_radius = 300
            angle_step = 2 * math.pi / len(unassigned_tasks) if unassigned_tasks else 0
            
            for i, (task_id, task_text, description, task_type) in enumerate(unassigned_tasks):
                angle = i * angle_step
                x = unassigned_radius * math.cos(angle)
                y = unassigned_radius * math.sin(angle)
                
                task_node = {"id": f"task_{task_id}", "text": task_text,
                           "x": x, "y": y, "type": "unassigned"}
                self.nodes.append(task_node)
                self.edges.append(("root", f"task_{task_id}"))
    
    def add_folder_hierarchy(self, folder_id, parent_x, parent_y, parent_radius):
        # Add subfolders
        subfolders = self.db.get_subfolders(folder_id)
        if subfolders:
            angle_step = 2 * math.pi / len(subfolders)
            radius = parent_radius * 0.8
            
            for i, (subfolder_id, subfolder_name, parent_id) in enumerate(subfolders):
                angle = i * angle_step
                x = parent_x + radius * math.cos(angle)
                y = parent_y + radius * math.sin(angle)
                
                folder_node = {"id": f"folder_{subfolder_id}", "text": subfolder_name, 
                              "x": x, "y": y, "type": "folder"}
                self.nodes.append(folder_node)
                self.edges.append((f"folder_{folder_id}", f"folder_{subfolder_id}"))
                
                # Recursively add subfolders
                self.add_folder_hierarchy(subfolder_id, x, y, radius)
        
        # Add tasks for this folder
        folder_tasks = self.db.get_tasks_in_folder(folder_id)
        if folder_tasks:
            task_angle_step = 2 * math.pi / len(folder_tasks)
            task_radius = parent_radius * 0.6
            
            for i, (task_id, task_text, description, task_type) in enumerate(folder_tasks):
                task_angle = i * task_angle_step
                task_x = parent_x + task_radius * math.cos(task_angle)
                task_y = parent_y + task_radius * math.sin(task_angle)
                
                task_node = {"id": f"task_{task_id}", "text": task_text,
                           "x": task_x, "y": task_y, "type": "task"}
                self.nodes.append(task_node)
                self.edges.append((f"folder_{folder_id}", f"task_{task_id}"))


class CustomCalendar(QCalendarWidget):
    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.dates_with_tasks = set()
        self.update_dates()
        
        # Set custom style for week days
        self.setStyleSheet("""
            QCalendarWidget QAbstractItemView:enabled {
                color: #d4d4d4;
                background-color: #252526;
                selection-background-color: #094771;
                selection-color: #ffffff;
            }
            QCalendarWidget QWidget {
                alternate-background-color: #2d2d30;
            }
            QCalendarWidget QToolButton {
                color: #cccccc;
                background-color: #2d2d30;
                font-weight: bold;
                font-size: 12px;
            }
            QCalendarWidget QMenu {
                background-color: #252526;
                color: #cccccc;
                border: 1px solid #3e3e42;
            }
            QCalendarWidget QSpinBox {
                background-color: #3c3c3c;
                color: #cccccc;
                border: 1px solid #464647;
                selection-background-color: #094771;
            }
            /* Style for week days header */
            QCalendarWidget QWidget#qt_calendar_navigationbar {
                background-color: #2d2d30;
                color: #cccccc;
            }
            /* Style for week numbers */
            QCalendarWidget QAbstractItemView:enabled {
                color: #969696;
                background-color: #1e1e1e;
                font-weight: bold;
            }
        """)
        
    def update_dates(self):
        self.dates_with_tasks = set(self.db.get_dates_with_tasks())
        self.updateCells()
        
    def paintCell(self, painter, rect, date):
        super().paintCell(painter, rect, date)
        
        # Style week days header and week numbers
        if date.day() == 1 or date.dayOfWeek() == 1:  # First day of month or Monday
            painter.save()
            if date.day() == 1:
                # First day of month - darker background
                painter.fillRect(rect, QColor(45, 45, 48))
            painter.setPen(QColor(204, 204, 204))
            painter.drawText(rect, Qt.AlignCenter, str(date.day()))
            painter.restore()
        
        date_str = date.toString("yyyy-MM-dd")
        if date_str in self.dates_with_tasks:
            painter.save()
            painter.setBrush(QColor(0, 122, 204))
            painter.setPen(Qt.NoPen)
            dot_size = 6
            dot_x = rect.right() - dot_size - 3
            dot_y = rect.top() + 3
            painter.drawEllipse(dot_x, dot_y, dot_size, dot_size)
            painter.restore()