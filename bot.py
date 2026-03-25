import asyncio, os, time
import discord
from discord import app_commands, Embed, ButtonStyle
from discord.ext import commands
from discord.ui import View, Button
from dotenv import load_dotenv

load_dotenv()

class PomodoroBot(commands.Bot):
    def __init__(self):
        # تفعيل الـ Intents المطلوبة
        intents = discord.Intents.default()
        intents.message_content = True 
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self):
        await self.tree.sync()
        print("✅ Commands synced!")

bot = PomodoroBot()

# لتتبع المهام الجارية وإلغائها عند الضغط على الزر
active_tasks = {}

class TimerView(View):
    def __init__(self, user_id):
        super().__init__(timeout=None)
        self.user_id = user_id

    @discord.ui.button(label="Stop Timer", style=ButtonStyle.danger) # الزر الأحمر
    async def stop(self, interaction: discord.Interaction, button: Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("هذا ليس مؤقتك!", ephemeral=True)
            return
        
        if self.user_id in active_tasks:
            active_tasks[self.user_id].cancel()
            del active_tasks[self.user_id]
            await interaction.response.send_message("🛑 تم إيقاف المؤقت.", ephemeral=True)
        else:
            await interaction.response.send_message("لا يوجد مؤقت نشط حالياً.", ephemeral=True)

async def run_timer(interaction, study, break_t, msg):
    user_id = interaction.user.id
    try:
        # وقت المذاكرة
        end_s = time.monotonic() + (study * 60)
        while time.monotonic() < end_s:
            rem = end_s - time.monotonic()
            m, s = divmod(int(rem), 60)
            await msg.edit(content=f"# 📖 Study: `{m:02d}:{s:02d}`")
            await asyncio.sleep(10)

        await interaction.channel.send(f"🔔 {interaction.user.mention} انتهت المذاكرة! بدأت الاستراحة.")
        
        # وقت البريك
        end_b = time.monotonic() + (break_t * 60)
        while time.monotonic() < end_b:
            rem = end_b - time.monotonic()
            m, s = divmod(int(rem), 60)
            await msg.edit(content=f"# ☕ Break: `{m:02d}:{s:02d}`")
            await asyncio.sleep(10)

        # رسالة النهاية (Embed)
        embed = Embed(title="✅ Timer Finished", color=discord.Color.green())
        embed.description = "انتهى الوقت المخصص للمذاكرة والاستراحة."
        embed.add_field(name="Study", value=f"{study}m")
        embed.add_field(name="Break", value=f"{break_t}m")
        await interaction.channel.send(embed=embed)
        
        if user_id in active_tasks: del active_tasks[user_id]

    except asyncio.CancelledError:
        await msg.edit(content="# 🛑 Timer Stopped", view=None)

@bot.tree.command(name="timer", description="تشغيل مؤقت المذاكرة")
async def timer(interaction: discord.Interaction, study: int=25, break_time: int=5):
    user_id = interaction.user.id
    if user_id in active_tasks:
        await interaction.response.send_message("لديك مؤقت يعمل بالفعل!", ephemeral=True)
        return

    await interaction.response.send_message("🚀 تم تشغيل المؤقت!", ephemeral=True)
    
    view = TimerView(user_id)
    msg = await interaction.channel.send(f"# 📖 Study: `{study:02d}:00`", view=view)
    
    task = asyncio.create_task(run_timer(interaction, study, break_time, msg))
    active_tasks[user_id] = task

bot.run(os.getenv("DISCORD_TOKEN"))