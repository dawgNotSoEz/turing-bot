"""
Event Management Cog
Handles community events, workshops, and activities.
"""

import logging
from datetime import datetime, timezone, timedelta
from typing import Optional, List

import discord
from discord.ext import commands
from discord import app_commands
from sqlalchemy import select, desc, and_, func

from config.database import get_session
from database.models import Event, User
from utils.decorators import is_registered_user, is_mentor_or_lead
from utils.helpers import create_embed
from config.settings import settings

logger = logging.getLogger(__name__)

class EventsCog(commands.Cog):
    """Event management commands and functionality."""
    
    def __init__(self, bot):
        self.bot = bot
        self.event_participants = {}  # In-memory storage for simplicity
    
    @app_commands.command(name="event", description="Event management commands")
    @app_commands.describe(
        action="Action to perform",
        title="Event title (for create)",
        description="Event description (for create)",
        start_time="Start time in format: YYYY-MM-DD HH:MM (UTC)",
        duration_hours="Duration in hours (default: 2)",
        event_type="Type of event",
        max_participants="Maximum participants (optional)",
        location="Event location or meeting link"
    )
    @app_commands.choices(action=[
        app_commands.Choice(name="create", value="create"),
        app_commands.Choice(name="list", value="list"),
        app_commands.Choice(name="join", value="join"),
        app_commands.Choice(name="leave", value="leave"),
        app_commands.Choice(name="details", value="details"),
        app_commands.Choice(name="my-events", value="my-events")
    ])
    @app_commands.choices(event_type=[
        app_commands.Choice(name="Workshop", value="workshop"),
        app_commands.Choice(name="Competition", value="competition"),
        app_commands.Choice(name="Meetup", value="meetup"),
        app_commands.Choice(name="Study Session", value="study_session"),
        app_commands.Choice(name="Hackathon", value="hackathon"),
        app_commands.Choice(name="Q&A Session", value="qna_session")
    ])
    @is_registered_user()
    async def event_command(
        self,
        interaction: discord.Interaction,
        action: str,
        title: Optional[str] = None,
        description: Optional[str] = None,
        start_time: Optional[str] = None,
        duration_hours: Optional[int] = 2,
        event_type: Optional[str] = "meetup",
        max_participants: Optional[int] = None,
        location: Optional[str] = None
    ):
        """Main event command with subcommands."""
        
        if action == "create":
            await self._handle_create_event(
                interaction, title, description, start_time, 
                duration_hours, event_type, max_participants, location
            )
        elif action == "list":
            await self._handle_list_events(interaction)
        elif action == "join":
            await self._handle_join_event(interaction)
        elif action == "leave":
            await self._handle_leave_event(interaction)
        elif action == "details":
            await self._handle_event_details(interaction)
        elif action == "my-events":
            await self._handle_my_events(interaction)
    
    @is_mentor_or_lead()
    async def _handle_create_event(
        self,
        interaction: discord.Interaction,
        title: Optional[str],
        description: Optional[str],
        start_time: Optional[str],
        duration_hours: int,
        event_type: str,
        max_participants: Optional[int],
        location: Optional[str]
    ):
        """Handle creating a new event."""
        
        if not all([title, description, start_time]):
            embed = create_embed(
                "Missing Information",
                "Please provide title, description, and start time to create an event.",
                discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        try:
            # Parse start time
            start_dt = datetime.strptime(start_time, "%Y-%m-%d %H:%M")
            start_dt = start_dt.replace(tzinfo=timezone.utc)
            
            # Calculate end time
            end_dt = start_dt + timedelta(hours=duration_hours)
            
            # Validate time (must be in the future)
            if start_dt <= datetime.now(timezone.utc):
                embed = create_embed(
                    "Invalid Time",
                    "Event start time must be in the future.",
                    discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
        except ValueError:
            embed = create_embed(
                "Invalid Time Format",
                "Please use format: YYYY-MM-DD HH:MM (e.g., 2024-12-25 15:30)",
                discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        async with get_session() as session:
            try:
                # Create event
                event = Event(
                    title=title,
                    description=description,
                    event_type=event_type,
                    start_time=start_dt,
                    end_time=end_dt,
                    max_participants=max_participants,
                    location=location
                )
                
                session.add(event)
                await session.commit()
                await session.refresh(event)
                
                # Create success embed
                embed = create_embed(
                    "✅ Event Created",
                    f"Event '{title}' has been created successfully!",
                    discord.Color.green()
                )
                
                embed.add_field(
                    name="📋 Event Details",
                    value=(
                        f"**Type:** {event_type.replace('_', ' ').title()}\n"
                        f"**Start:** <t:{int(start_dt.timestamp())}:F>\n"
                        f"**Duration:** {duration_hours} hour{'s' if duration_hours != 1 else ''}\n"
                        f"**Max Participants:** {max_participants or 'Unlimited'}"
                    ),
                    inline=True
                )
                
                if location:
                    embed.add_field(
                        name="📍 Location",
                        value=location,
                        inline=True
                    )
                
                embed.add_field(
                    name="🎯 Next Steps",
                    value=(
                        "• Event announcement will be posted\n"
                        "• Members can join using `/event join`\n"
                        "• You'll be notified before the event starts"
                    ),
                    inline=False
                )
                
                embed.set_footer(text=f"Event ID: {event.id}")
                
                await interaction.response.send_message(embed=embed)
                
                # Post event announcement
                await self._post_event_announcement(event)
                
                logger.info(f"Event created by {interaction.user}: {title}")
                
            except Exception as e:
                logger.error(f"Error creating event: {e}")
                embed = create_embed(
                    "Error",
                    "Failed to create event. Please try again later.",
                    discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
    
    async def _handle_list_events(self, interaction: discord.Interaction):
        """Handle listing upcoming events."""
        
        async with get_session() as session:
            # Get upcoming events (next 30 days)
            now = datetime.now(timezone.utc)
            future_date = now + timedelta(days=30)
            
            events = await session.execute(
                select(Event)
                .where(
                    and_(
                        Event.start_time >= now,
                        Event.start_time <= future_date,
                        Event.is_active == True
                    )
                )
                .order_by(Event.start_time)
                .limit(10)
            )
            
            event_list = events.scalars().all()
            
            if not event_list:
                embed = create_embed(
                    "No Upcoming Events",
                    "There are no upcoming events scheduled. Check back later!",
                    discord.Color.orange()
                )
                await interaction.response.send_message(embed=embed)
                return
            
            embed = create_embed(
                "📅 Upcoming Events",
                f"Next {len(event_list)} events in the community",
                discord.Color.blue()
            )
            
            events_text = ""
            for i, event in enumerate(event_list, 1):
                time_until = event.start_time - now
                days_until = time_until.days
                hours_until = time_until.seconds // 3600
                
                events_text += (
                    f"**{i}. {event.title}** ({event.event_type.replace('_', ' ').title()})\n"
                    f"   📅 <t:{int(event.start_time.timestamp())}:F>\n"
                    f"   ⏰ In {days_until}d {hours_until}h • "
                    f"👥 {event.current_participants}/{event.max_participants or '∞'}\n"
                    f"   *{event.description[:80]}{'...' if len(event.description) > 80 else ''}*\n\n"
                )
            
            embed.add_field(
                name="🗓️ Event Schedule",
                value=events_text.strip(),
                inline=False
            )
            
            embed.add_field(
                name="🎯 How to Join",
                value="Use `/event join` and select an event to participate!",
                inline=False
            )
            
            embed.set_footer(text="Use /event details for more information about specific events")
            
            await interaction.response.send_message(embed=embed)
    
    async def _handle_join_event(self, interaction: discord.Interaction):
        """Handle joining an event (with event selection)."""
        
        async with get_session() as session:
            # Get available events
            now = datetime.now(timezone.utc)
            
            events = await session.execute(
                select(Event)
                .where(
                    and_(
                        Event.start_time >= now,
                        Event.is_active == True
                    )
                )
                .order_by(Event.start_time)
                .limit(25)  # Discord select menu limit
            )
            
            event_list = events.scalars().all()
            
            if not event_list:
                embed = create_embed(
                    "No Available Events",
                    "There are no upcoming events to join.",
                    discord.Color.orange()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            # Create selection dropdown
            class EventSelectView(discord.ui.View):
                def __init__(self, events_list):
                    super().__init__(timeout=60.0)
                    self.events_list = events_list
                
                @discord.ui.select(
                    placeholder="Select an event to join...",
                    options=[
                        discord.SelectOption(
                            label=f"{event.title[:90]}{'...' if len(event.title) > 90 else ''}",
                            description=f"{event.event_type.replace('_', ' ').title()} • {event.start_time.strftime('%m/%d %H:%M UTC')}",
                            value=str(event.id)
                        ) for event in events_list[:25]
                    ]
                )
                async def select_event(self, select_interaction: discord.Interaction, select: discord.ui.Select):
                    event_id = int(select.values[0])
                    selected_event = next(e for e in self.events_list if e.id == event_id)
                    
                    await self._join_specific_event(select_interaction, selected_event)
                
                async def _join_specific_event(self, select_interaction: discord.Interaction, event: Event):
                    """Join a specific event."""
                    user_id = select_interaction.user.id
                    
                    # Check if already joined
                    if event.id in self.get_event_participants(event.id) and user_id in self.get_event_participants(event.id):
                        embed = create_embed(
                            "Already Joined",
                            f"You've already joined '{event.title}'!",
                            discord.Color.orange()
                        )
                        await select_interaction.response.send_message(embed=embed, ephemeral=True)
                        return
                    
                    # Check capacity
                    if event.max_participants and event.current_participants >= event.max_participants:
                        embed = create_embed(
                            "Event Full",
                            f"'{event.title}' has reached maximum capacity ({event.max_participants} participants).",
                            discord.Color.red()
                        )
                        await select_interaction.response.send_message(embed=embed, ephemeral=True)
                        return
                    
                    # Add participant
                    self.add_participant(event.id, user_id)
                    event.current_participants += 1
                    
                    embed = create_embed(
                        "✅ Joined Event",
                        f"You've successfully joined '{event.title}'!",
                        discord.Color.green()
                    )
                    
                    embed.add_field(
                        name="📋 Event Details",
                        value=(
                            f"**Type:** {event.event_type.replace('_', ' ').title()}\n"
                            f"**Start:** <t:{int(event.start_time.timestamp())}:F>\n"
                            f"**Duration:** {(event.end_time - event.start_time).seconds // 3600} hours\n"
                            f"**Participants:** {event.current_participants}/{event.max_participants or '∞'}"
                        ),
                        inline=True
                    )
                    
                    if event.location:
                        embed.add_field(
                            name="📍 Location",
                            value=event.location,
                            inline=True
                        )
                    
                    embed.add_field(
                        name="⏰ Reminder",
                        value="You'll receive a notification before the event starts!",
                        inline=False
                    )
                    
                    await select_interaction.response.send_message(embed=embed, ephemeral=True)
                
                def get_event_participants(self, event_id: int) -> set:
                    """Get participants for an event."""
                    return getattr(self, 'event_participants', {}).get(event_id, set())
                
                def add_participant(self, event_id: int, user_id: int):
                    """Add participant to an event."""
                    if not hasattr(self, 'event_participants'):
                        self.event_participants = {}
                    if event_id not in self.event_participants:
                        self.event_participants[event_id] = set()
                    self.event_participants[event_id].add(user_id)
            
            embed = create_embed(
                "📅 Join Event",
                "Select an event you'd like to join:",
                discord.Color.blue()
            )
            
            view = EventSelectView(event_list)
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
    
    async def _handle_leave_event(self, interaction: discord.Interaction):
        """Handle leaving an event."""
        # Similar implementation to join, but for leaving
        embed = create_embed(
            "Leave Event",
            "Event leaving functionality would be implemented here with a similar dropdown selection.",
            discord.Color.blue()
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    async def _handle_event_details(self, interaction: discord.Interaction):
        """Handle viewing detailed event information."""
        # Implementation for viewing detailed event info
        embed = create_embed(
            "Event Details",
            "Event details view functionality would be implemented here.",
            discord.Color.blue()
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    async def _handle_my_events(self, interaction: discord.Interaction):
        """Handle viewing user's joined events."""
        user_id = interaction.user.id
        
        embed = create_embed(
            "📅 My Events",
            "Your upcoming events and participation history",
            discord.Color.blue()
        )
        
        # Get user's joined events (from in-memory storage for now)
        joined_events = []
        for event_id, participants in self.event_participants.items():
            if user_id in participants:
                joined_events.append(event_id)
        
        if not joined_events:
            embed.add_field(
                name="No Events Joined",
                value="You haven't joined any events yet. Use `/event list` to see available events!",
                inline=False
            )
        else:
            embed.add_field(
                name="📝 Joined Events",
                value=f"You've joined {len(joined_events)} upcoming event{'s' if len(joined_events) != 1 else ''}.",
                inline=False
            )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    async def _post_event_announcement(self, event: Event):
        """Post event announcement to the designated channel."""
        if not hasattr(settings, 'EVENTS_CHANNEL_ID') or not settings.EVENTS_CHANNEL_ID:
            return
        
        channel = self.bot.get_channel(settings.EVENTS_CHANNEL_ID)
        if not channel:
            return
        
        try:
            embed = create_embed(
                f"🎉 New Event: {event.title}",
                event.description,
                discord.Color.gold()
            )
            
            embed.add_field(
                name="📋 Event Info",
                value=(
                    f"**Type:** {event.event_type.replace('_', ' ').title()}\n"
                    f"**Start:** <t:{int(event.start_time.timestamp())}:F>\n"
                    f"**Duration:** {(event.end_time - event.start_time).seconds // 3600} hours\n"
                    f"**Max Participants:** {event.max_participants or 'Unlimited'}"
                ),
                inline=True
            )
            
            if event.location:
                embed.add_field(
                    name="📍 Location",
                    value=event.location,
                    inline=True
                )
            
            embed.add_field(
                name="🎯 How to Join",
                value="Use `/event join` to participate in this event!",
                inline=False
            )
            
            embed.set_footer(text=f"Event ID: {event.id}")
            
            message = await channel.send(embed=embed)
            
            # Update event with announcement message ID
            async with get_session() as session:
                event.announcement_message_id = message.id
                session.add(event)
                await session.commit()
            
        except Exception as e:
            logger.error(f"Failed to post event announcement: {e}")

async def setup(bot):
    """Setup function for loading the cog."""
    await bot.add_cog(EventsCog(bot))
