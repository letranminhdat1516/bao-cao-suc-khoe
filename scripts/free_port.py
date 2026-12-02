"""Print the first free TCP port on 127.0.0.1 from 8000 to 8020 (used by Mo-ung-dung.bat)."""
import socket

for port in range(8000, 8021):
    s = socket.socket()
    try:
        s.bind(("127.0.0.1", port))
        print(port)
        break
    except OSError:
        pass
    finally:
        s.close()
