"""Serve the local review UI with byte ranges required for video frame seeking."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse, re

class RangeHandler(SimpleHTTPRequestHandler):
    def send_head(self):
        self.byte_range=None
        path=Path(self.translate_path(self.path))
        requested=self.headers.get('Range')
        if not requested or not path.is_file():return super().send_head()
        match=re.fullmatch(r'bytes=(\d*)-(\d*)',requested.strip())
        size=path.stat().st_size
        if not match or not size:
            self.send_error(416);return None
        lo,hi=match.groups()
        start=int(lo) if lo else max(0,size-int(hi or size))
        end=min(int(hi),size-1) if hi and lo else size-1
        if start>=size or start>end:
            self.send_response(416);self.send_header('Content-Range',f'bytes */{size}');self.end_headers();return None
        source=path.open('rb');source.seek(start);self.byte_range=(start,end)
        self.send_response(206)
        self.send_header('Content-Type',self.guess_type(str(path)))
        self.send_header('Content-Length',str(end-start+1))
        self.send_header('Content-Range',f'bytes {start}-{end}/{size}')
        self.send_header('Accept-Ranges','bytes');self.end_headers();return source
    def end_headers(self):
        self.send_header('Cache-Control','no-cache')
        super().end_headers()
    def copyfile(self,source,outputfile):
        if self.byte_range is None:return super().copyfile(source,outputfile)
        remaining=self.byte_range[1]-self.byte_range[0]+1
        while remaining>0:
            data=source.read(min(1024*1024,remaining))
            if not data:break
            outputfile.write(data);remaining-=len(data)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=8766);args=parser.parse_args()
    root=Path(__file__).resolve().parents[1]
    def handler(*a,**kw):return RangeHandler(*a,directory=str(root),**kw)
    print(f'http://127.0.0.1:{args.port}/qa/review-v2.html',flush=True)
    ThreadingHTTPServer(('127.0.0.1',args.port),handler).serve_forever()
