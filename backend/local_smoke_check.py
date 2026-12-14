import io
import time
import cv2
import httpx
from PIL import Image, ImageDraw, ImageFont

c = httpx.Client(base_url='http://127.0.0.1:8000/api/v1', trust_env=False, timeout=30)
r = c.post('/auth/register', json={'name':'Local Smoke Test','email':f'smoke{time.time_ns()}@example.com','password':'SecurePass123'})
r.raise_for_status()
c.headers['Authorization'] = 'Bearer ' + r.json()['access_token']
cases = {
 'text': [{'text':'Hi team, the project meeting is at 4 PM tomorrow.'}, {'text':'URGENT SBI KYC blocked! Share your OTP immediately to unlock your account.'}],
 'email': [{'subject':'Meeting notes','sender':'colleague@example.com','body':'Please review the notes from our team meeting tomorrow.'},{'subject':'Account locked','sender':'security@example.com','body':'Urgent verify your password and OTP immediately at http://bank-verify-login.xyz'}],
 'url': [{'url':'https://example.com'},{'url':'http://bank-verify-login.xyz/secure/login'}],
 'job': [{'description':'We invite you to interview for a software engineer role next week.'},{'description':'Guaranteed job without interview! Pay Rs 2000 registration fee on WhatsApp.'}],
 'payment': [{'message':'Dinner was 500 rupees. Please pay your share when convenient.'},{'message':'To receive your refund approve the collect request and enter your UPI PIN immediately.'}]
}
for kind, inputs in cases.items():
 for item in inputs:
  r=c.post('/scan/'+kind,json={**item,'save_history':False}); r.raise_for_status(); d=r.json(); print(kind, d['risk_level'], d['risk_score'])
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 27)
for text in ['Team meeting tomorrow at 4 PM', 'URGENT BANK KYC BLOCKED SHARE OTP NOW']:
 im=Image.new('RGB',(800,120),'white'); ImageDraw.Draw(im).text((10,30),text,font=font,fill='black'); b=io.BytesIO(); im.save(b,format='PNG')
 r=c.post('/scan/screenshot',files={'file':('sample.png',b.getvalue(),'image/png')}); r.raise_for_status(); d=r.json(); print('screenshot',d['risk_level'],d['risk_score'])
for payload in ['https://example.com','upi://pay?pa=scam@okaxis&am=1999&tn=Refund%20Cashback']:
 mat=cv2.QRCodeEncoder_create().encode(payload); mat=cv2.resize(mat,(330,330),interpolation=cv2.INTER_NEAREST); mat=cv2.copyMakeBorder(mat,40,40,40,40,cv2.BORDER_CONSTANT,value=255); _, png=cv2.imencode('.png',mat)
 r=c.post('/scan/qr',files={'file':('qr.png',png.tobytes(),'image/png')}); r.raise_for_status(); d=r.json(); print('qr',d['risk_level'],d['risk_score'],[f['type'] for f in d['red_flags']])
