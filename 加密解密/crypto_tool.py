import sys
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLabel, QTextEdit, QPushButton, 
                             QRadioButton, QLineEdit, QMessageBox, QGroupBox)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.backends import default_backend
import binascii


class CryptoTool(QMainWindow):
    def __init__(self):
        super().__init__()
        self.initUI()
        
    def initUI(self):
        self.setWindowTitle('字符串加密解密工具')
        self.setGeometry(100, 100, 800, 600)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        
        title_label = QLabel('TripleDES 加密/解密工具')
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(title_label)
        
        key_layout = QHBoxLayout()
        key_label = QLabel('密钥:')
        self.key_input = QLineEdit()
        self.key_input.setText('888888')
        self.key_input.setPlaceholderText('请输入密钥（默认: 888888）')
        key_layout.addWidget(key_label)
        key_layout.addWidget(self.key_input)
        main_layout.addLayout(key_layout)
        
        mode_group = QGroupBox('选择操作')
        mode_layout = QHBoxLayout()
        self.encrypt_radio = QRadioButton('加密')
        self.decrypt_radio = QRadioButton('解密')
        self.decrypt_radio.setChecked(True)
        mode_layout.addWidget(self.encrypt_radio)
        mode_layout.addWidget(self.decrypt_radio)
        mode_group.setLayout(mode_layout)
        main_layout.addWidget(mode_group)
        
        input_label = QLabel('输入内容:')
        main_layout.addWidget(input_label)
        
        self.input_text = QTextEdit()
        self.input_text.setPlaceholderText('请输入要加密或解密的内容...')
        main_layout.addWidget(self.input_text)
        
        button_layout = QHBoxLayout()
        self.process_btn = QPushButton('执行')
        self.process_btn.clicked.connect(self.process_text)
        self.clear_btn = QPushButton('清空')
        self.clear_btn.clicked.connect(self.clear_all)
        self.copy_btn = QPushButton('复制结果')
        self.copy_btn.clicked.connect(self.copy_result)
        
        button_layout.addWidget(self.process_btn)
        button_layout.addWidget(self.clear_btn)
        button_layout.addWidget(self.copy_btn)
        main_layout.addLayout(button_layout)
        
        output_label = QLabel('输出结果:')
        main_layout.addWidget(output_label)
        
        self.output_text = QTextEdit()
        self.output_text.setReadOnly(True)
        main_layout.addWidget(self.output_text)
        
        self.process_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                font-size: 14px;
                padding: 8px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        
        self.clear_btn.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                font-size: 14px;
                padding: 8px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #da190b;
            }
        """)
        
        self.copy_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                font-size: 14px;
                padding: 8px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #0b7dda;
            }
        """)
    
    def des_encrypt_ecb(self, plain_text, key='888888'):
        """ECB模式DES加密"""
        try:
            key_bytes = key.encode('utf-8').ljust(8, b'\0')[:8]
            
            cipher = Cipher(algorithms.TripleDES(key_bytes), modes.ECB(), backend=default_backend())
            encryptor = cipher.encryptor()
            
            plain_bytes = plain_text.encode('utf-8')
            
            padder = padding.PKCS7(64).padder()
            padded_data = padder.update(plain_bytes) + padder.finalize()
            
            encrypted_bytes = encryptor.update(padded_data) + encryptor.finalize()
            
            encrypted_hex = binascii.hexlify(encrypted_bytes).decode('utf-8')
            
            # 去掉最后16位字符
            if len(encrypted_hex) > 16:
                encrypted_hex = encrypted_hex[:-16]
            
            return encrypted_hex
            
        except Exception as e:
            return f"加密失败: {str(e)}"
    
    def des_decrypt_ecb(self, encrypted_hex, key='888888'):
        """ECB模式DES解密"""
        try:
            key_bytes = key.encode('utf-8').ljust(8, b'\0')[:8]
            
            cipher = Cipher(algorithms.TripleDES(key_bytes), modes.ECB(), backend=default_backend())
            decryptor = cipher.decryptor()
            
            encrypted_bytes = binascii.unhexlify(encrypted_hex)
            
            decrypted_bytes = decryptor.update(encrypted_bytes) + decryptor.finalize()
            
            try:
                unpadder = padding.PKCS7(64).unpadder()
                decrypted_bytes = unpadder.update(decrypted_bytes) + unpadder.finalize()
            except:
                pass
            
            try:
                return decrypted_bytes.decode('utf-8')
            except UnicodeDecodeError:
                return binascii.hexlify(decrypted_bytes).decode('utf-8')
                
        except Exception as e:
            return f"解密失败: {str(e)}"
    
    def process_text(self):
        input_text = self.input_text.toPlainText().strip()
        key = self.key_input.text().strip() or '888888'
        
        if not input_text:
            QMessageBox.warning(self, '警告', '请输入要处理的内容！')
            return
        
        try:
            if self.encrypt_radio.isChecked():
                result = self.des_encrypt_ecb(input_text, key)
                self.output_text.setText(result)
                if not result.startswith("加密失败"):
                    QMessageBox.information(self, '成功', '加密完成！')
            else:
                input_text = input_text.replace(' ', '').replace('\n', '')
                result = self.des_decrypt_ecb(input_text, key)
                self.output_text.setText(result)
                if not result.startswith("解密失败"):
                    QMessageBox.information(self, '成功', '解密完成！')
        except Exception as e:
            QMessageBox.critical(self, '错误', f'处理失败: {str(e)}')
    
    def clear_all(self):
        self.input_text.clear()
        self.output_text.clear()
        self.key_input.setText('888888')
    
    def copy_result(self):
        result = self.output_text.toPlainText()
        if result:
            clipboard = QApplication.clipboard()
            clipboard.setText(result)
            QMessageBox.information(self, '成功', '结果已复制到剪贴板！')
        else:
            QMessageBox.warning(self, '警告', '没有可复制的内容！')


def main():
    app = QApplication(sys.argv)
    crypto_tool = CryptoTool()
    crypto_tool.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()