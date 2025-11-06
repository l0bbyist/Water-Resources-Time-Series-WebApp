# readings/models.py

from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal

# ============================================
# CUSTOM USER MODEL
# ============================================

class User(AbstractUser):
    """
    Extended User model with custom roles for water readings system.
    Roles: SUPER_USER (Django admin), BASIN_ADMIN (manages basin), READER (field staff)
    """
    
    class Role(models.TextChoices):
        SUPER_USER = 'SUPER_USER', 'Super User'
        BASIN_ADMIN = 'BASIN_ADMIN', 'Basin Administrator'
        READER = 'READER', 'Reader'
    
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.READER,
        help_text="User role in the system"
    )
    phone_number = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        help_text="Contact phone number"
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Is this user account active?"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'users'
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.get_full_name()} ({self.role})"
    
    def get_full_name(self):
        """Return user's full name or username"""
        full_name = super().get_full_name()
        return full_name if full_name else self.username

    # ===== NEW: ensure superuser has role SUPER_USER =====
    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = self.Role.SUPER_USER
        super().save(*args, **kwargs)


# ============================================
# BASIN MODEL
# ============================================

class Basin(models.Model):
    """
    Water basin/watershed - top level geographical unit
    """
    basin_code = models.CharField(
        max_length=20,
        unique=True,
        help_text="Unique basin identifier (e.g., RUVU, WAMI, RUFIJI)"
    )
    basin_name = models.CharField(
        max_length=100,
        help_text="Full name of the basin"
    )
    description = models.TextField(
        blank=True,
        null=True,
        help_text="Description of the basin"
    )
    area_km2 = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        blank=True,
        null=True,
        help_text="Basin area in square kilometers"
    )
    # Basin administrators - users who manage this basin
    administrators = models.ManyToManyField(
        User,
        related_name='managed_basins',
        limit_choices_to={'role': User.Role.BASIN_ADMIN},
        blank=True,
        help_text="Users who administer this basin"
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Is this basin active in the system?"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'basins'
        verbose_name = 'Basin'
        verbose_name_plural = 'Basins'
        ordering = ['basin_name']
    
    def __str__(self):
        return f"{self.basin_code} - {self.basin_name}"
    
    def get_active_sites_count(self):
        """Return number of active sites in this basin"""
        return self.sites.filter(is_active=True).count()


# ============================================
# BASIN SITE MODEL (Monitoring Locations)
# ============================================

class BasinSite(models.Model):
    """
    Monitoring site/station within a basin - where readings are taken
    Aquarius equivalent: Location
    """
    
    class SiteType(models.TextChoices):
        STREAM_GAUGE = 'STREAM_GAUGE', 'Stream Gauging Station'
        LAKE = 'LAKE', 'Lake Monitoring'
        GROUNDWATER = 'GROUNDWATER', 'Groundwater Well'
        RESERVOIR = 'RESERVOIR', 'Reservoir'
        WEATHER = 'WEATHER', 'Weather Station'
    
    # Foreign key to Basin
    basin = models.ForeignKey(
        Basin,
        on_delete=models.CASCADE,
        related_name='sites',
        help_text="Basin this site belongs to"
    )
    
    # Site identification (Aquarius compatible)
    site_code = models.CharField(
        max_length=20,
        unique=True,
        help_text="Unique site identifier for Aquarius (e.g., MGETA001)"
    )
    site_name = models.CharField(
        max_length=100,
        help_text="Descriptive name of the site"
    )
    description = models.TextField(
        blank=True,
        null=True,
        help_text="Detailed description of the site"
    )
    
    # Geographic data (displayed but not duplicated in readings)
    latitude = models.DecimalField(
        max_digits=10,
        decimal_places=8,
        validators=[MinValueValidator(Decimal('-90')), MaxValueValidator(Decimal('90'))],
        help_text="Latitude in decimal degrees"
    )
    longitude = models.DecimalField(
        max_digits=11,
        decimal_places=8,
        validators=[MinValueValidator(Decimal('-180')), MaxValueValidator(Decimal('180'))],
        help_text="Longitude in decimal degrees"
    )
    elevation = models.DecimalField(
        max_digits=8,
        decimal_places=3,
        blank=True,
        null=True,
        help_text="Elevation above sea level in meters"
    )
    
    # Site classification
    site_type = models.CharField(
        max_length=30,
        choices=SiteType.choices,
        default=SiteType.STREAM_GAUGE,
        help_text="Type of monitoring site"
    )
    
    # Site photo

    # Assigned readers - field staff who can take readings at this site
    assigned_readers = models.ManyToManyField(
        User,
        related_name='assigned_sites',
        limit_choices_to={'role': User.Role.READER},
        blank=True,
        help_text="Readers assigned to this site"
    )
    
    is_active = models.BooleanField(
        default=True,
        help_text="Is this site currently active?"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'basin_sites'
        verbose_name = 'Basin Site'
        verbose_name_plural = 'Basin Sites'
        ordering = ['basin', 'site_name']
        indexes = [
            models.Index(fields=['site_code']),
            models.Index(fields=['basin', 'is_active']),
        ]
    
    def __str__(self):
        return f"{self.site_code} - {self.site_name}"
    
    def get_location_display(self):
        """Return formatted location string"""
        return f"{self.latitude}°, {self.longitude}°"
    
    def get_latest_reading(self):
        """Return the most recent reading for this site"""
        return self.readings.order_by('-scheduled_datetime').first()


# ============================================
# PARAMETER MODEL
# ============================================

class Parameter(models.Model):
    """
    Measurement parameters (Stage, Flow, Temperature, etc.)
    Aquarius equivalent: Parameter
    """
    parameter_code = models.CharField(
        max_length=20,
        unique=True,
        help_text="Aquarius parameter code (e.g., STAGE, FLOW, TEMP)"
    )
    parameter_name = models.CharField(
        max_length=50,
        help_text="Descriptive parameter name"
    )
    unit = models.CharField(
        max_length=20,
        help_text="Unit of measurement (e.g., m, cms, °C)"
    )
    description = models.TextField(
        blank=True,
        null=True,
        help_text="Parameter description"
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Is this parameter active?"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'parameters'
        verbose_name = 'Parameter'
        verbose_name_plural = 'Parameters'
        ordering = ['parameter_name']
    
    def __str__(self):
        return f"{self.parameter_code} - {self.parameter_name} ({self.unit})"


# ============================================
# READING SCHEDULE MODEL
# ============================================

class ReadingSchedule(models.Model):
    """
    Defines scheduled reading times for site-parameter combinations
    """
    
    class ScheduleName(models.TextChoices):
        MORNING = 'MORNING', 'Morning (06:00)'
        NOON = 'NOON', 'Noon (12:00)'
        EVENING = 'EVENING', 'Evening (18:00)'
    
    site = models.ForeignKey(
        BasinSite,
        on_delete=models.CASCADE,
        related_name='schedules',
        help_text="Site for this schedule"
    )
    parameter = models.ForeignKey(
        Parameter,
        on_delete=models.CASCADE,
        related_name='schedules',
        help_text="Parameter to be measured"
    )
    schedule_name = models.CharField(
        max_length=30,
        choices=ScheduleName.choices,
        help_text="Time slot name"
    )
    scheduled_time = models.TimeField(
        help_text="Scheduled time for reading (HH:MM:SS)"
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Is this schedule active?"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'reading_schedules'
        verbose_name = 'Reading Schedule'
        verbose_name_plural = 'Reading Schedules'
        unique_together = [['site', 'parameter', 'schedule_name']]
        ordering = ['site', 'scheduled_time']
    
    def __str__(self):
        return f"{self.site.site_code} - {self.parameter.parameter_code} - {self.schedule_name}"


# ============================================
# READING MODEL (Time-Series Data)
# ============================================

class Reading(models.Model):
    """
    Individual reading/measurement taken at a site
    Aquarius equivalent: Time-Series Point
    """
    
    class QualityGrade(models.TextChoices):
        A = 'A', 'Excellent - On-time, validated'
        B = 'B', 'Good - Slightly late'
        C = 'C', 'Fair - Late or minor issues'
        D = 'D', 'Poor - Very late or data issues'
        E = 'E', 'Estimated - Interpolated value'
    
    class WeatherCondition(models.TextChoices):
        CLEAR = 'CLEAR', 'Clear'
        CLOUDY = 'CLOUDY', 'Cloudy'
        RAINY = 'RAINY', 'Rainy'
        STORMY = 'STORMY', 'Stormy'
        FOGGY = 'FOGGY', 'Foggy'
    
    # Foreign keys
    site = models.ForeignKey(
        BasinSite,
        on_delete=models.CASCADE,
        related_name='readings',
        help_text="Site where reading was taken"
    )
    parameter = models.ForeignKey(
        Parameter,
        on_delete=models.CASCADE,
        related_name='readings',
        help_text="Parameter measured"
    )
    reader = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='readings_taken',
        help_text="User who took the reading"
    )
    
    # Time tracking (scheduled vs actual)
    reading_date = models.DateField(
        help_text="Date of the reading"
    )
    scheduled_time = models.TimeField(
        help_text="Scheduled time for reading (06:00, 12:00, 18:00)"
    )
    scheduled_datetime = models.DateTimeField(
        help_text="Combined scheduled date and time (for Aquarius export)"
    )
    actual_reading_time = models.DateTimeField(
        blank=True,
        null=True,
        help_text="Actual time when physical reading was taken"
    )
    submitted_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When data was submitted to system"
    )
    
    # Reading data
    reading_value = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        help_text="Measured value"
    )
    quality_grade = models.CharField(
        max_length=1,
        choices=QualityGrade.choices,
        default=QualityGrade.A,
        help_text="Quality grade (Aquarius compatible)"
    )
    
    # Additional metadata
    comments = models.TextField(
        blank=True,
        null=True,
        help_text="Notes about the reading"
    )
    
    weather_condition = models.CharField(
        max_length=50,
        choices=WeatherCondition.choices,
        blank=True,
        null=True,
        help_text="Weather at time of reading"
    )
    
    # Validation and export tracking
    is_validated = models.BooleanField(
        default=False,
        help_text="Has this reading been validated?"
    )
    validated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='readings_validated',
        help_text="User who validated this reading"
    )
    validated_at = models.DateTimeField(
        blank=True,
        null=True,
        help_text="When reading was validated"
    )
    is_exported = models.BooleanField(
        default=False,
        help_text="Has been exported to Aquarius?"
    )
    exported_at = models.DateTimeField(
        blank=True,
        null=True,
        help_text="When exported to Aquarius"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'readings'
        verbose_name = 'Reading'
        verbose_name_plural = 'Readings'
        ordering = ['-scheduled_datetime']
        indexes = [
            models.Index(fields=['site', 'reading_date']),
            models.Index(fields=['scheduled_datetime']),
            models.Index(fields=['quality_grade']),
            models.Index(fields=['is_exported']),
        ]
    
    def __str__(self):
        return f"{self.site.site_code} - {self.parameter.parameter_code} - {self.scheduled_datetime}"
    
    def save(self, *args, **kwargs):
        """
        Auto-assign quality grade based on time difference
        """
        if self.actual_reading_time and not self.quality_grade:
            time_diff = (self.actual_reading_time - self.scheduled_datetime).total_seconds() / 60
            
            if abs(time_diff) <= 30:
                self.quality_grade = self.QualityGrade.A
            elif abs(time_diff) <= 120:
                self.quality_grade = self.QualityGrade.B
            elif abs(time_diff) <= 240:
                self.quality_grade = self.QualityGrade.C
            else:
                self.quality_grade = self.QualityGrade.D
        
        super().save(*args, **kwargs)
    
    def get_time_difference(self):
        """Return time difference between scheduled and actual in minutes"""
        if self.actual_reading_time:
            diff = (self.actual_reading_time - self.scheduled_datetime).total_seconds() / 60
            return round(diff, 0)
        return None
    
    def is_late(self):
        """Check if reading was taken late"""
        if self.actual_reading_time:
            return self.actual_reading_time > self.scheduled_datetime
        return False


# ============================================
# EXPORT LOG MODEL
# ============================================

class ExportLog(models.Model):
    """
    Track exports to Aquarius for audit trail
    """
    
    class ExportType(models.TextChoices):
        CSV = 'CSV', 'CSV File'
        XML = 'XML', 'XML File'
        API = 'API', 'Direct API'
    
    class ExportStatus(models.TextChoices):
        SUCCESS = 'SUCCESS', 'Success'
        FAILED = 'FAILED', 'Failed'
        PARTIAL = 'PARTIAL', 'Partial'
    
    export_type = models.CharField(
        max_length=20,
        choices=ExportType.choices,
        help_text="Export format"
    )
    file_name = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        help_text="Generated file name"
    )
    exported_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='exports',
        help_text="User who initiated export"
    )
    start_date = models.DateField(help_text="Export start date")
    end_date = models.DateField(help_text="Export end date")
    total_records = models.IntegerField(help_text="Number of records exported")
    export_status = models.CharField(
        max_length=20,
        choices=ExportStatus.choices,
        default=ExportStatus.SUCCESS,
        help_text="Export status"
    )
    error_message = models.TextField(
        blank=True,
        null=True,
        help_text="Error details if failed"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'export_logs'
        verbose_name = 'Export Log'
        verbose_name_plural = 'Export Logs'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.export_type} - {self.created_at.date()} - {self.export_status}"
