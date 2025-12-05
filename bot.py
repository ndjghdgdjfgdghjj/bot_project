# bot.py - استثمار كل 21 دقيقة
import os
import sys
import time
import re
import logging
from telethon.sync import TelegramClient
from telethon.errors import SessionPasswordNeededError, FloodWaitError

# ========== إعدادات ==========
import warnings
warnings.filterwarnings('ignore')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(message)s',
    datefmt='%H:%M:%S'
)
logger = logging.getLogger(__name__)
logging.getLogger('telethon').setLevel(logging.ERROR)

# ========== بيانات البوت ==========
api_id = int(os.environ.get('API_ID', 33523429))
api_hash = os.environ.get('API_HASH', "b293c850e6e916d7a840ac6a5ac0ad09")
session_name = os.environ.get('SESSION_NAME', "ahmed_fixed")
GROUP_ID = int(os.environ.get('GROUP_ID', -1003270915951))

# ========== إعدادات التوقيت ==========
INVESTMENT_INTERVAL = 21  # دقائق بين كل استثمار
COMMANDS_INTERVAL = 11    # دقائق بين الأوامر (بخشيش، راتب، فلوسي)

# ========== متغيرات التتبع ==========
last_investment_time = 0
investment_cycle = 1
commands_cycle = 1

def connect_telegram():
    """الاتصال بتليجرام"""
    try:
        logger.info("🔗 جاري الاتصال بتليجرام...")
        client = TelegramClient(session_name, api_id, api_hash)
        client.start()
        
        me = client.get_me()
        logger.info(f"✅ متصل كـ: {me.first_name}")
        return client
        
    except SessionPasswordNeededError:
        logger.error("🔐 مطلوب كود التحقق بخطوتين!")
        return None
    except Exception as e:
        logger.error(f"❌ فشل الاتصال: {e}")
        return None

def extract_money_from_text(text):
    """استخراج المبلغ من النص"""
    patterns = [
        r'`(\d+)`',  # `66873`
        r'فلوسك.*?(\d[\d,]*) ريال',
        r'(\d[\d,]*) ريال.*?فلوسك',
        r'(\d+)\s*ر\.س',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            amount_str = match.group(1).replace(',', '').replace(' ', '')
            try:
                return int(amount_str)
            except ValueError:
                continue
    return 0

def send_three_commands(client):
    """إرسال الأوامر الثلاثة (بخشيش، راتب، فلوسي)"""
    global commands_cycle
    
    try:
        logger.info(f"\n📊 دورة الأوامر رقم: {commands_cycle}")
        
        # إرسال الأوامر
        logger.info("📤 جاري إرسال الأوامر...")
        for cmd in ["بخشيش", "راتب", "فلوسي"]:
            logger.info(f"   ↗️  {cmd}")
            client.send_message(GROUP_ID, cmd)
            time.sleep(2)
        
        # انتظار الرد
        logger.info("⏳ انتظار 5 ثواني...")
        time.sleep(5)
        
        # البحث عن الرد
        logger.info("🔍 جاري البحث عن الرد...")
        messages = client.get_messages(GROUP_ID, limit=5)
        
        current_money = 0
        for msg in messages:
            if msg.text and any(keyword in msg.text for keyword in ["فلوسك", "ريال", "ر.س"]):
                amount = extract_money_from_text(msg.text)
                if amount > 0:
                    current_money = amount
                    logger.info(f"💰 رصيد الحالي: {amount:,} ريال")
                    break
        
        commands_cycle += 1
        return current_money
        
    except FloodWaitError as e:
        logger.warning(f"⏳ FloodWait: انتظار {e.seconds} ثانية...")
        time.sleep(e.seconds)
        return 0
    except Exception as e:
        logger.error(f"❌ خطأ في إرسال الأوامر: {e}")
        return 0

def send_investment(client, amount):
    """إرسال أمر الاستثمار"""
    global investment_cycle
    
    try:
        if amount <= 0:
            logger.warning("⚠️  لا يمكن الاستثمار بمبلغ صفر")
            return False
        
        logger.info(f"\n💼 دورة الاستثمار رقم: {investment_cycle}")
        logger.info(f"💰 جاري استثمار: {amount:,} ريال")
        
        client.send_message(GROUP_ID, f"استثمار {amount}")
        
        logger.info(f"✅ تم الاستثمار بنجاح: {amount:,} ريال")
        investment_cycle += 1
        return True
        
    except Exception as e:
        logger.error(f"❌ خطأ في الاستثمار: {e}")
        return False

def wait_minutes(minutes, reason=""):
    """انتظار عدد من الدقائق"""
    total_seconds = minutes * 60
    
    for remaining in range(total_seconds, 0, -60):
        mins_left = remaining // 60
        if mins_left % 5 == 0 or mins_left <= 3:  # تحديث كل 5 دقائق
            logger.info(f"   ⏱️  {reason} باقي {mins_left} دقيقة")
        time.sleep(60)

def run_bot():
    """تشغيل البوت الرئيسي"""
    global last_investment_time
    
    logger.info("=" * 60)
    logger.info("🤖 بوت وعد - استثمار كل 21 دقيقة")
    logger.info(f"⏰ الإعدادات: استثمار كل {INVESTMENT_INTERVAL} دقيقة")
    logger.info(f"⏰ الإعدادات: أوامر كل {COMMANDS_INTERVAL} دقيقة")
    logger.info("=" * 60)
    
    # الاتصال
    client = connect_telegram()
    if not client:
        logger.error("🚫 لا يمكن الاتصال، إعادة المحاولة بعد 60 ثانية...")
        time.sleep(60)
        return
    
    # تهيئة الوقت
    last_investment_time = time.time()
    logger.info(f"⏰ أول استثمار سيكون بعد {INVESTMENT_INTERVAL} دقيقة")
    
    # الحلقة الرئيسية
    while True:
        current_time = time.time()
        time_since_last_investment = (current_time - last_investment_time) / 60  # بالدقائق
        
        # تحقق إذا حان وقت الاستثمار (كل 21 دقيقة)
        if time_since_last_investment >= INVESTMENT_INTERVAL:
            logger.info(f"\n{'='*40}")
            logger.info(f"🔄 حان وقت الاستثمار!")
            logger.info(f"⏰ مضى {time_since_last_investment:.1f} دقيقة منذ آخر استثمار")
            logger.info(f"{'='*40}")
            
            # 1. إرسال الأوامر لمعرفة الرصيد
            current_money = send_three_commands(client)
            
            # 2. الاستثمار
            if current_money > 0:
                send_investment(client, current_money)
                last_investment_time = time.time()  # تحديث وقت آخر استثمار
                
                # الانتظار حتى الدورة القادمة
                next_investment = INVESTMENT_INTERVAL
                logger.info(f"⏳ الانتظار {next_investment} دقيقة للاستثمار القادم...")
                wait_minutes(next_investment, "للاستثمار القادم")
                
            else:
                logger.warning("⚠️  لم أجد رصيداً للاستثمار، إعادة المحاولة بعد 5 دقائق")
                time.sleep(5 * 60)  # انتظار 5 دقائق
            
        else:
            # وقت الاستثمار لم يحن بعد، فقط أرسل الأوامر العادية
            minutes_until_investment = INVESTMENT_INTERVAL - time_since_last_investment
            logger.info(f"\n📊 الأوامر العادية")
            logger.info(f"⏰ الاستثمار القادم بعد: {minutes_until_investment:.1f} دقيقة")
            
            # إرسال الأوامر العادية
            current_money = send_three_commands(client)
            
            # انتظار حتى الدورة القادمة للأوامر
            logger.info(f"⏳ الانتظار {COMMANDS_INTERVAL} دقيقة للأوامر القادمة...")
            wait_minutes(COMMANDS_INTERVAL, "للأوامر القادمة")
        
        # إعادة الاتصال إذا فقد
        try:
            client.get_me()  # اختبار الاتصال
        except:
            logger.warning("📡 فقدان الاتصال، إعادة المحاولة...")
            client.disconnect()
            time.sleep(5)
            client = connect_telegram()

if __name__ == "__main__":
    # حلقة إعادة التشغيل اللا نهائية
    while True:
        try:
            run_bot()
        except KeyboardInterrupt:
            logger.info("\n🛑 تم إيقاف البوت يدوياً")
            break
        except Exception as e:
            logger.error(f"🔥 خطأ حرج: {e}")
            logger.info("🔄 إعادة التشغيل بعد 30 ثانية...")
            time.sleep(30)