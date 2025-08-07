import discord
from discord.ext import commands
from discord.ui import Button, View
import asyncio
import os


intents = discord.Intents.all()
bot = commands.Bot(command_prefix='?', intents=intents)

# ✅ Bot is ready
@bot.event
async def on_ready():
    print(f'✅ Bot is online as {bot.user}')
    await bot.change_presence(activity=discord.Game(name="Managing Server"))

    try:
        bot.add_view(TicketButtonView())  # Register persistent view
        print("✅ Ticket view loaded successfully.")
    except Exception as e:
        print(f"❌ Failed to load persistent view: {e}")


# Cooldown
@bot.event
async def on_command(ctx):
    await ctx.channel.typing()

# Apply global cooldown to all commands
@bot.before_invoke
@commands.cooldown(1, 2, commands.BucketType.user)
async def cooldown_check(ctx):
    pass


# 🔨 Ban
@bot.command()
@commands.has_permissions(ban_members=True)
async def ban(ctx, member: discord.Member, *, reason="No reason provided"):
    await member.ban(reason=reason)
    await ctx.send(f'🔨 {member} has been banned.\nReason: {reason}')

# 🔓 Unban
@bot.command()
@commands.has_permissions(ban_members=True)
async def unban(ctx, user_id: int):
    user = await bot.fetch_user(user_id)
    await ctx.guild.unban(user)
    await ctx.send(f'✅ Unbanned {user.name}')

# Kick
@bot.command()
@commands.has_permissions(kick_members=True)
async def kick(ctx,member: discord.Member,*,reason="no reason provided"):
    await member.kick(reason=reason)
    await ctx.send(f'{member.mention} has been kicked.\nReason: {reason}')


# Invite/Unkick
@bot.command()
@commands.has_permissions(create_instant_invite=True)
async def invite(ctx, channel: discord.TextChannel= None):
    channel = channel or ctx.channel
    invite = await channel.create_invite(max_uses=5,unique=True)
    await ctx.send(f"🔗 𝗛𝗲𝗿𝗲'𝘀 𝘆𝗼𝘂𝗿 𝗜𝗻𝘃𝗶𝘁𝗲 𝗹𝗶𝗻𝗸:\n{invite.url}")

# 🔇 Mute
@bot.command()
@commands.has_permissions(manage_roles=True)
async def mute(ctx, member: discord.Member):
    mute_role = discord.utils.get(ctx.guild.roles, name="Muted")
    if not mute_role:
        mute_role = await ctx.guild.create_role(name="Muted")
        for channel in ctx.guild.channels:
            await channel.set_permissions(mute_role, send_messages=False, speak=False)
    await member.add_roles(mute_role)
    await ctx.send(f'🔇 {member.mention} has been muted.')

# 🔊 Unmute
@bot.command()
@commands.has_permissions(manage_roles=True)
async def unmute(ctx, member: discord.Member):
    mute_role = discord.utils.get(ctx.guild.roles, name="Muted")
    if mute_role in member.roles:
        await member.remove_roles(mute_role)
        await ctx.send(f'🔊 {member.mention} has been unmuted.')
    else:
        await ctx.send("⚠️ User is not muted.")

# 📝 Label (stylized rule text)
@bot.command()
async def label(ctx, *, message: str):
    lines = message.split("\\n")  # Use \n in command to break lines
    max_length = max(len(line) for line in lines)

    top = f"{'═' * (max_length + 2)}"
    bottom = f"{'═' * (max_length + 2)}"
    middle = [f"{line.ljust(max_length)}" for line in lines]

    boxed_message = "\n".join([top] + middle + [bottom])
    await ctx.send(f"```{boxed_message}```")

# Chat
@bot.command()
@commands.has_permissions(manage_messages=True)
async def clear(ctx, amount: int = 10):
    await ctx.channel.purge(limit=amount + 1)
    await ctx.send(f"🧹 Cleared {amount} messages!", delete_after=3)


# User Join/Leave
@bot.event
async def on_member_join(member):
    channel = discord.utils.get(member.guild.text_channels, name="👋・joins-leaves")
    if channel:
        await channel.send(f"🗳️ Welcome {member.mention} to the server!")
  # Try common role names
    common_roles = ["Member", "Members", "member", "👤 Member", "👥 Members", "User", "Newbie"]
    role_to_assign = None

    for role_name in common_roles:
        role = discord.utils.get(member.guild.roles, name=role_name)
        if role:
            role_to_assign = role
            break

  #  if role_to_assign:
   #     try:
    #        await member.add_roles(role_to_assign)
     #       print(f"✅ Assigned role: {role_to_assign.name} to {member.name}")
      #  except discord.Forbidden:
       #     print("❌ Missing permission to assign roles.")

@bot.event
async def on_member_remove(member):
    log_channel = discord.utils.get(member.guild.text_channels, name="👋・joins-leaves")
    if log_channel:
        await log_channel.send(f"⭕ {member.name} has left the server.")


# Spam/Links
invite_warned_users = set()
@bot.event
async def on_message(message):
    if message.author.bot:
        return

    # Detect Discord invite links
    if "discord.gg/" in message.content or "discord.com/invite/" in message.content:
        try:
            await message.delete()  # ✅ Delete the message instantly
        except discord.Forbidden:
            print("❌ Bot lacks permission to delete message.")

        if message.author.id in invite_warned_users:
            # Second offense → Mute
            mute_role = discord.utils.get(message.guild.roles, name="Muted")
            if not mute_role:
                mute_role = await message.guild.create_role(name="Muted")
                for channel in message.guild.channels:
                    await channel.set_permissions(mute_role, send_messages=False, speak=False)
            await message.author.add_roles(mute_role)
            await message.channel.send(f"🔇 {message.author.mention} has been muted for repeated invite links.")
        else:
            # First offense → Warn
            try:
                await message.author.send("⚠️ Please do not share Discord invite links. Next time, you'll be muted.")
            except discord.Forbidden:
                print("⚠️ Could not DM the user.")
            invite_warned_users.add(message.author.id)

    await bot.process_commands(message)

# Ticket Panel

from discord.ui import Button, View

class TicketButtonView(View):
    def __init__(self):
        super().__init__(timeout=None)  # Persistent view (no timeout)

    @discord.ui.button(label="Open Ticket 🎟️", style=discord.ButtonStyle.green, custom_id="open_ticket_button")
    async def open_ticket(self, interaction: discord.Interaction, button: Button):
        guild = interaction.guild
        author = interaction.user

        category = discord.utils.get(guild.categories, name="Tickets")
        if not category:
            category = await guild.create_category("Tickets")

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            author: discord.PermissionOverwrite(read_messages=True, send_messages=True),
        }

        support_role = discord.utils.get(guild.roles, name="Support")
        if support_role:
            overwrites[support_role] = discord.PermissionOverwrite(read_messages=True, send_messages=True)

        channel_name = f"ticket-{author.name}".replace(" ", "-").lower()
        existing = discord.utils.get(guild.text_channels, name=channel_name)
        if existing:
            await interaction.response.send_message(f"❗ You already have a ticket: {existing.mention}", ephemeral=True)
            return

        channel = await guild.create_text_channel(channel_name, overwrites=overwrites, category=category)
        await channel.send(f"🎟️ Hello {author.mention}, our team will be with you shortly!\n `Available to you so you can wait for a while.")
        await interaction.response.send_message(f"✅ Your ticket has been created: {channel.mention}", ephemeral=True)


@bot.command()
async def ticketpanel(ctx):
    embed = discord.Embed(
        title="Need Support?",
        description=(
            "Need help or have a question?\n\n"
            "Click the button below to open a private support ticket.\n"
            "Our team will assist you with:\n"
            "• General support and questions\n"
            "• Git or coding help\n"
            "• Staff apply for Discord\n"
            "• Or any other issue you’re facing\n\n"
            "We’re here to help — one-on-one, privately."
        ),
        color=0x00ff00
    )
    await ctx.send(embed=embed, view=TicketButtonView())





# Ticket close/open
@bot.command()
async def close(ctx):
    if ctx.channel.category and ctx.channel.category.name == "Tickets":
        await ctx.send("🔒 Closing ticket in 5 seconds...")
        await asyncio.sleep(5)
        await ctx.channel.delete()
    else:
        await ctx.send("❌ This is not a ticket channel.")

# Commands list menu
bot.remove_command("help")
@bot.command()
async def help(ctx):
    embed = discord.Embed(title="🤖 Atomx Bot Commands", color=0x00ffcc)
    embed.add_field(name="?ticket", value="Open a support ticket", inline=False)
    embed.add_field(name="?tictet close", value="close a ticket", inline=False)
    embed.add_field(name="?clear [number]", value="Clear messages", inline=False)
    embed.add_field(name="?ban @user", value="Ban a member", inline=False)
    embed.add_field(name="?mute @user", value="Mute a member", inline=False)
    embed.set_footer(text="Need help? Contact the server Admin.")
    await ctx.send(embed=embed)


# 🔐 Error handler for permission errors
@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        await ctx.send("❌ You don't have permission to use this command.")
    elif isinstance(error, commands.MissingRequiredArgument):
        await ctx.send("⚠️ Missing argument. Please check your command.")
    elif isinstance(error, commands.BadArgument):
        await ctx.send("❌ Invalid user or ID.")
    else:
        raise error  # show full error in console for devs

# 🔑 Run your bot

bot.run(os.environ["TOKEN"])