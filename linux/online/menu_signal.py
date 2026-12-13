"""Read the login overlay from the game drawable on X11 and rootless XWayland."""
import ctypes as c
import sys


class Cookie(c.Structure):
    _fields_ = [('sequence', c.c_uint)]


class MenuSignal:
    """Qt's XCB grabWindow can read the black root window under KWin.

    Request just the two colored markers from the XID itself. A separate XCB
    connection keeps Qt's event queue untouched. XCB replies are caller-owned.
    """
    def __init__(self):
        xcb = c.CDLL('libxcb.so.1')
        ptr = c.c_void_p

        def bind(name, result, *args):
            func = getattr(xcb, name)
            func.argtypes = args
            func.restype = result
            return func

        self.get_image = bind('xcb_get_image', Cookie, ptr, c.c_uint8, c.c_uint32,
                              c.c_int16, c.c_int16, c.c_uint16, c.c_uint16, c.c_uint32)
        self.reply = bind('xcb_get_image_reply', ptr, ptr, Cookie, ptr)
        self.length = bind('xcb_get_image_data_length', c.c_int, ptr)
        self.data = bind('xcb_get_image_data', ptr, ptr)
        self.disconnect = bind('xcb_disconnect', None, ptr)
        self.free = c.CDLL(None).free
        self.free.argtypes = [ptr]
        self.free.restype = None
        self.connection = bind('xcb_connect', ptr, c.c_char_p, ptr)(None, None)
        if bind('xcb_connection_has_error', c.c_int, ptr)(self.connection):
            self.close()
            raise RuntimeError('Cannot connect to the Last Moon X11 display.')

    def close(self):
        if self.connection:
            self.disconnect(self.connection)
            self.connection = None

    def visible(self, window):
        w,h = window.width(),window.height()
        if w < 100 or h < 100:
            return False
        # Centers of the two rectangles defined by stage.py, on one scanline.
        x = int(w*.975)
        width = int(w*.985)-x+1
        cookie = self.get_image(self.connection, 2, int(window.winId()), x,
                                int(h*.017), width, 1, 0xffffffff)
        result = self.reply(self.connection, cookie, None)
        if not result:  # Unmapped, minimized or already closed
            return False
        try:
            depth = c.c_uint8.from_address(result+1).value
            if depth not in (24,30,32) or self.length(result) < width*4:
                return False
            pixels = c.string_at(self.data(result), width*4)
            bits = 10 if depth == 30 else 8
            mask = (1 << bits)-1
            for raw,expected in ((pixels[:4],(45,193,231)),(pixels[-4:],(119,68,182))):
                value = int.from_bytes(raw,sys.byteorder)
                rgb = [((value >> shift) & mask)*255//mask for shift in (bits*2,bits,0)]
                if sum(abs(a-b) for a,b in zip(rgb,expected)) >= 30:
                    return False
            return True
        finally:
            self.free(result)
