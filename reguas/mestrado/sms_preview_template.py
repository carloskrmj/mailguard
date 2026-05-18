_SMS_HTML_PREVIEW_TEMPLATE = """<!doctype html>
<html>
<head>
	<meta name="viewport" content="width=device-width, initial-scale=1.0">
	<meta name="description" content="SMS Preview">
	<style>
	html, body { margin: 0; padding: 0; height: 100%; width: 100%; font-family: sans-serif; background-color: #ECEBEA; line-height: 1.4; }
	.sms-previewer { width: inherit; height: inherit; position: relative; }
	header { height: 45px; background-color: #16325C; text-align: center; color: #fff; padding: 12px 8px 8px; }
	.user-icon { width: 22px; height: 22px; margin: 0 auto 4px; background: url('https://image.s8.exacttarget.com/lib/fe8e1c72746d057a70/m/1/bdf53405-b91f-461f-b82c-d4d8fbe46097.png'); }
	.from-name { font-size: 12px; }
	.sms-content-container { padding: 24px 12px; }
	.text-bubble { position: relative; padding: 12px; background: white; border-radius: 10px; color: black; display: block; font-size: 14px; max-width: 214px; margin: 0px 54px 8px 7px; word-break: break-word; white-space: pre-wrap; }
	.text-bubble:before { content: ""; position: absolute; z-index: 2; bottom: -2px; left: -7px; height: 20px; border-left: 20px solid white; border-bottom-right-radius: 16px 14px; transform: translate(0, -2px); }
	.text-bubble:after { content: ""; position: absolute; z-index: 3; bottom: -2px; left: 4px; width: 26px; height: 20px; background: #ecebea; border-bottom-right-radius: 10px; transform: translate(-30px, -2px); }
	.clearfix:after { visibility: hidden; display: block; content: ""; clear: both; height: 0; }
	</style>
</head>
<body>
	<div class="sms-previewer">
		<header>
			<div class="user-icon"></div>
			<div class="from-name">[FROM NAME]</div>
		</header>
		<div class="sms-content-container clearfix">
			<div class="text-bubble"><span>{sms_text}</span></div>
		</div>
	</div>
</body>
</html>"""

print(_SMS_HTML_PREVIEW_TEMPLATE.replace("{sms_text}", "FGV: Teste html preview"))
