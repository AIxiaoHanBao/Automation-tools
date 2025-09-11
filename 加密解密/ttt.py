from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.backends import default_backend
import binascii

def des_decrypt_ecb(encrypted_hex, key='888888'):
    """
    ECB模式DES解密
    """
    try:
        # 准备密钥（8字节）
        key_bytes = key.encode('utf-8').ljust(8, b'\0')[:8]
        
        # 创建DES解密器
        cipher = Cipher(algorithms.TripleDES(key_bytes), modes.ECB(), backend=default_backend())
        decryptor = cipher.decryptor()
        
        # 十六进制转字节
        encrypted_bytes = binascii.unhexlify(encrypted_hex)
        
        # 解密
        decrypted_bytes = decryptor.update(encrypted_bytes) + decryptor.finalize()
        
        # 尝试移除PKCS7填充
        try:
            unpadder = padding.PKCS7(64).unpadder()
            decrypted_bytes = unpadder.update(decrypted_bytes) + unpadder.finalize()
        except:
            pass
        
        # 尝试解码
        try:
            return decrypted_bytes.decode('utf-8')
        except UnicodeDecodeError:
            return binascii.hexlify(decrypted_bytes).decode('utf-8')
            
    except Exception as e:
        return f"解密失败: {str(e)}"

# 要解密的字符串
encrypted_hex = "bf83b7732e3f5bf5ad22926241626b12ae3f10a0213a580887c4c25bf4476db6f15db86af66cde6a44bbc80eaa39a8d838800a8d7f478d849e89ba9a33cb578d52f2acfaa3153a39d04ffd561ab21b64a97fbe820a0b26719d872be3d0d819f95a4fd933cc83c23d1350c6f78d6299407d1a77b09b5a39381c2c0c18f56eae7c4b5e8ba02c5922dcc381cea801c91db34a0021606646db0b716a589fd6c583f91e3a9cb03c1d757663b216ad828df8da0af27faf3e73a3afa05daa43f2be64de321d1bb83310a2c654e378473d5dc6fce45007daaa592eb2dbbf02b55fe30c4caed6dc0699e83db37ad0d99fbab5a7d70c9d83941e8353f1716a589fd6c583f92caed55cda967a29994fc5e286ae7a3e1a5d5aa150bfdf0e45f3376ec7f5711c3f72747cdc36223409b5ba542f1fee3565394c67bc1e86a5046b1c06e61e5cc8f2aef90cd4683c59bb853c8748c86b5db3ea7357325a8f353cd3802672a78540ecd2b8f4f9f322945943584506e7a2a67fcc1c302dfc92246a7b2700f997c385a61c38c37d892507e923d7c9bb4d247dc06c9e0ce132abbd64f0f04e7ec276c156536da0d0b3d58cb738b9a92ea0d9bb7e0a79d5e0f35b020dbb2edff9fde8b7306d414640673ebf9fe89eb224683db70c726a77fbd73aa90c9d83941e8353f1c851719d5bd32ee351746cbbf9dde9e2cac315c975ecd6a5221df669f92c3b6d5d9d8e39572faf8636496be97aec1db2bbf5cdf32c90b55f4af3154716c679f65c38678aa09278fb03a28fcb68a4c3133881c0435575da02ea60413146a3bd68577bf7f785a82033fa687136ee615df3f76a6f4df1f406d8dbbd59ed813722d0d2075e18013ad07ff7ee56f31109e55eea9a13629958095ed61eb4ecf8cca9fdb58f07bef2cb0db0e72c8ad6e99e6e3d65b7c559b95612b48380922cec347bae5316d45983b280d9045bfb0444155aadc17bd8f5b38e00cda632385af8acdfea194eabefdcf0cd2ea8c616eee80f4d1403bc1488c1513229ca13c02368762cf5e68ec34c82975e5800edf21652ce88b65edac20e0253491110e5e381147a7587faa5fd1065fd27f6f8783d1f7759bfb02999e8d594391ae5e1b7c22d3fed384ee4e26cf8dd0a4f5734f68c7f611e3f899484ee1c0313b6044fe258b0b951b99f"

# 尝试解密
print("解密结果:")
result = des_decrypt_ecb(encrypted_hex)
print(result)

#加密
