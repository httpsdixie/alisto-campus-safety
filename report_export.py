#!/usr/bin/env python3
"""
Report Export Module for Alisto!
Generates CSV and PDF reports for university maintenance tracking
"""

import csv
import io
from datetime import datetime, timedelta
from typing import List, Optional
from sqlalchemy.orm import Session
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from models import Report, User
from utils import utc_now

def calculate_report_statistics(reports: List[Report]) -> dict:
    """Calculate aggregated statistics for reports"""
    stats = {
        'total_reports': len(reports),
        'categories': {},
        'priorities': {},
        'statuses': {},
        'resolution_times': {
            '0-24 hours': 0,
            '1-3 days': 0,
            '3-7 days': 0,
            '1-2 weeks': 0,
            '2+ weeks': 0,
            'Not resolved': 0
        },
        'outstanding_issues': 0,
        'avg_resolution_time': 0
    }
    
    total_resolution_time = 0
    resolved_count = 0
    
    for report in reports:
        # Category counts
        category = report.category or "Not categorized"
        stats['categories'][category] = stats['categories'].get(category, 0) + 1
        
        # Priority counts
        priority = report.priority or "Not prioritized"
        stats['priorities'][priority] = stats['priorities'].get(priority, 0) + 1
        
        # Status counts
        stats['statuses'][report.status] = stats['statuses'].get(report.status, 0) + 1
        
        # Outstanding issues (not resolved)
        if report.status not in ['resolved', 'closed']:
            stats['outstanding_issues'] += 1
        
        # Resolution time analysis with error handling
        try:
            if report.resolved_at and report.created_at:
                delta = report.resolved_at - report.created_at
                hours = delta.total_seconds() / 3600
                total_resolution_time += hours
                resolved_count += 1
                
                if hours <= 24:
                    stats['resolution_times']['0-24 hours'] += 1
                elif hours <= 72:
                    stats['resolution_times']['1-3 days'] += 1
                elif hours <= 168:
                    stats['resolution_times']['3-7 days'] += 1
                elif hours <= 336:
                    stats['resolution_times']['1-2 weeks'] += 1
                else:
                    stats['resolution_times']['2+ weeks'] += 1
            else:
                stats['resolution_times']['Not resolved'] += 1
        except (AttributeError, TypeError):
            stats['resolution_times']['Not resolved'] += 1
    
    # Calculate average resolution time
    if resolved_count > 0:
        stats['avg_resolution_time'] = total_resolution_time / resolved_count
    
    return stats



def get_date_range(period: str) -> tuple:
    """Get start and end dates for the specified period"""
    now = utc_now()
    
    if period == 'weekly':
        start_date = now - timedelta(days=7)
    elif period == 'monthly':
        start_date = now - timedelta(days=30)
    elif period == 'quarterly':
        start_date = now - timedelta(days=90)
    elif period == 'yearly':
        start_date = now - timedelta(days=365)
    else:
        raise ValueError(f"Invalid period: {period}")
    
    return start_date, now

def get_reports_for_period(db: Session, period: str) -> List[Report]:
    """Get all reports for the specified period, excluding rejected reports"""
    start_date, end_date = get_date_range(period)
    
    # Use joinedload to ensure reporter and feedback data is loaded
    from sqlalchemy.orm import joinedload
    
    reports = db.query(Report).options(
        joinedload(Report.reporter),
        joinedload(Report.feedback)
    ).filter(
        Report.created_at >= start_date,
        Report.created_at <= end_date,
        Report.status != 'rejected'  # Exclude rejected reports
    ).order_by(Report.created_at.desc()).all()
    
    return reports

def generate_csv_report(db: Session, period: str) -> str:
    """Generate simple CSV report with key metrics and report data"""
    reports = get_reports_for_period(db, period)
    stats = calculate_report_statistics(reports)
    
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Summary metrics
    writer.writerow(['CAMPUS SAFETY REPORT SUMMARY'])
    writer.writerow(['Period', f"{get_date_range(period)[0].strftime('%Y-%m-%d')} to {get_date_range(period)[1].strftime('%Y-%m-%d')}"])
    writer.writerow(['Total Reports', stats['total_reports']])
    writer.writerow(['Resolved Reports', stats['statuses'].get('Resolved', 0)])
    writer.writerow(['Outstanding Issues', stats['outstanding_issues']])
    writer.writerow(['Average Resolution Time (Hours)', f"{stats['avg_resolution_time']:.1f}" if stats['avg_resolution_time'] else 'N/A'])
    writer.writerow([])
    
    # Category summary
    writer.writerow(['CATEGORY BREAKDOWN'])
    writer.writerow(['Category', 'Count'])
    for category, count in stats['categories'].items():
        writer.writerow([category, count])
    writer.writerow([])
    
    # Report details (simplified)
    writer.writerow(['REPORT DETAILS'])
    writer.writerow([
        'Date',
        'Title',
        'Location',
        'Category',
        'Priority',
        'Status',
        'Assigned Staff',
        'Resolution Time (Hours)'
    ])
    
    for report in reports:
        # Calculate resolution time
        resolution_time = "N/A"
        try:
            if report.resolved_at and report.created_at:
                delta = report.resolved_at - report.created_at
                resolution_time = f"{delta.total_seconds() / 3600:.1f}"
        except (AttributeError, TypeError):
            resolution_time = "N/A"
        
        # Format date
        date_str = report.created_at.strftime('%Y-%m-%d') if report.created_at else "Unknown"
        
        writer.writerow([
            date_str,
            report.title or "Untitled",
            report.location or "Unknown",
            report.category or "Not categorized",
            report.priority or "Not prioritized",
            report.status or "Unknown",
            report.assigned_staff or "Pending Assignment",
            resolution_time
        ])
    
    csv_content = output.getvalue()
    output.close()
    
    return csv_content

def generate_pdf_report(db: Session, period: str) -> bytes:
    """Generate landscape PDF report with dashboard-style layout"""
    reports = get_reports_for_period(db, period)
    start_date, end_date = get_date_range(period)
    stats = calculate_report_statistics(reports)
    
    # Create PDF in landscape orientation with professional margins
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(A4), rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
    
    elements = []
    styles = getSampleStyleSheet()
    
    # Define professional color scheme
    primary_color = colors.Color(0.137, 0, 0)  # Dark red #8B0000
    accent_color = colors.Color(1, 0.843, 0)   # Gold #FFD700
    light_gray = colors.Color(0.95, 0.95, 0.95)
    dark_gray = colors.Color(0.4, 0.4, 0.4)
    
    # Large bold centered header title - bigger than section headers (14pt)
    header_style = ParagraphStyle('MainHeader', parent=styles['Normal'], 
                                fontSize=24, fontName='Helvetica-Bold', 
                                textColor=colors.black, alignment=1)
    header_table = Table([
        [Paragraph('<b>EVSU-OC CAMPUS SAFETY</b>', header_style)]
    ], colWidths=[8*inch])
    header_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (0, 0), 'CENTER'),            # Center the title
        ('VALIGN', (0, 0), (0, 0), 'MIDDLE'),           # Vertical center alignment
        ('TOPPADDING', (0, 0), (0, 0), 20),
        ('BOTTOMPADDING', (0, 0), (0, 0), 20),
    ]))
    elements.append(header_table)
    elements.append(Spacer(1, 20))
    
    # Professional info section
    period_text = f"<b>Reporting Period:</b> {start_date.strftime('%B %d, %Y')} - {end_date.strftime('%B %d, %Y')}"
    generated_text = f"<b>Generated:</b> {utc_now().strftime('%B %d, %Y at %I:%M %p')}"
    
    info_table = Table([
        [Paragraph(period_text, styles['Normal']), Paragraph(generated_text, styles['Normal'])]
    ], colWidths=[4.5*inch, 3.5*inch])
    info_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), light_gray),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('LEFTPADDING', (0, 0), (-1, -1), 12),
        ('RIGHTPADDING', (0, 0), (-1, -1), 12),
    ]))
    elements.append(info_table)
    elements.append(Spacer(1, 25))
    
    # Professional KPI cards with enhanced styling
    kpi_headers = ['TOTAL REPORTS', 'RESOLVED', 'IN PROGRESS', 'OUTSTANDING', 'AVG RESOLUTION']
    kpi_values = [
        str(stats['total_reports']),
        str(stats['statuses'].get('Resolved', 0)),
        str(stats['statuses'].get('In Progress', 0)),
        str(stats['outstanding_issues']),
        f"{stats['avg_resolution_time']:.1f}h" if stats['avg_resolution_time'] else 'N/A'
    ]
    
    # Create individual KPI cards with different colors
    kpi_cards = []
    card_colors = [primary_color, colors.green, colors.orange, colors.red, colors.blue]
    
    for i, (header, value) in enumerate(zip(kpi_headers, kpi_values)):
        card = Table([
            [header],
            [value]
        ], colWidths=[1.6*inch])
        card.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), card_colors[i]),
            ('BACKGROUND', (0, 1), (-1, 1), colors.white),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('TEXTCOLOR', (0, 1), (-1, 1), card_colors[i]),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTNAME', (0, 1), (-1, 1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('FONTSIZE', (0, 1), (-1, 1), 20),
            ('TOPPADDING', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 2, colors.white),
        ]))
        kpi_cards.append(card)
    
    # Arrange KPI cards in a row
    kpi_row = Table([kpi_cards], colWidths=[1.6*inch] * 5)
    kpi_row.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    elements.append(kpi_row)
    elements.append(Spacer(1, 30))
    
    # Professional section header with consistent Helvetica font
    section_style = ParagraphStyle('SectionHeader', parent=styles['Heading2'], 
                                 fontSize=14, fontName='Helvetica-Bold', 
                                 textColor=primary_color, spaceAfter=10)
    
    # Enhanced breakdown tables with professional styling
    if stats['categories'] or stats['priorities']:
        elements.append(Paragraph("PERFORMANCE BREAKDOWN", section_style))
        
        left_data = []
        right_data = []
        
        # Categories with enhanced styling
        if stats['categories']:
            left_data.append(['Category', 'Count', 'Percentage'])
            for category, count in stats['categories'].items():
                percentage = (count / stats['total_reports'] * 100) if stats['total_reports'] > 0 else 0
                left_data.append([category, str(count), f"{percentage:.1f}%"])
        
        # Priorities with enhanced styling
        if stats['priorities']:
            right_data.append(['Priority Level', 'Count', 'Percentage'])
            for priority, count in stats['priorities'].items():
                percentage = (count / stats['total_reports'] * 100) if stats['total_reports'] > 0 else 0
                right_data.append([priority, str(count), f"{percentage:.1f}%"])
        
        if left_data and right_data:
            # Enhanced categories table
            cat_table = Table(left_data, colWidths=[2.2*inch, 0.7*inch, 0.8*inch])
            cat_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), primary_color),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
                ('ALIGN', (2, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('TOPPADDING', (0, 0), (-1, -1), 8),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                ('GRID', (0, 0), (-1, -1), 1, light_gray),
                ('LINEBELOW', (0, 0), (-1, 0), 2, colors.white),
            ]))
            
            # Enhanced priority table
            pri_table = Table(right_data, colWidths=[2.2*inch, 0.7*inch, 0.8*inch])
            pri_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), accent_color),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
                ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
                ('ALIGN', (2, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('TOPPADDING', (0, 0), (-1, -1), 8),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                ('GRID', (0, 0), (-1, -1), 1, light_gray),
                ('LINEBELOW', (0, 0), (-1, 0), 2, colors.black),
            ]))
            
            # Professional spacing between tables
            spacer_cell = Paragraph("", styles['Normal'])
            combined_table = Table([[cat_table, spacer_cell, pri_table]], colWidths=[3.7*inch, 0.6*inch, 3.7*inch])
            combined_table.setStyle(TableStyle([
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('LEFTPADDING', (0, 0), (-1, -1), 0),
                ('RIGHTPADDING', (0, 0), (-1, -1), 0),
            ]))
            
            elements.append(combined_table)
            elements.append(Spacer(1, 30))
    
    # Enhanced reports table with professional styling
    if reports:
        elements.append(Paragraph("ALL REPORTS SUMMARY", section_style))
        
        report_data = [['Date', 'Report Title', 'Location', 'Category', 'Priority', 'Status', 'Assigned To']]
        
        for report in reports:  # Show all reports for the selected period
            date_str = report.created_at.strftime('%m/%d/%Y') if report.created_at else 'Unknown'
            title_str = (report.title[:30] + '...') if len(report.title or '') > 30 else (report.title or 'Untitled')
            location_str = (report.location[:18] + '...') if len(report.location or '') > 18 else (report.location or 'Unknown')
            category_str = report.category or 'N/A'
            priority_str = report.priority or 'N/A'
            status_str = report.status or 'Unknown'
            assigned_str = (report.assigned_staff[:12] + '...') if len(report.assigned_staff or '') > 12 else (report.assigned_staff or 'Unassigned')
            
            report_data.append([date_str, title_str, location_str, category_str, priority_str, status_str, assigned_str])
        
        # Professional reports table
        report_table = Table(report_data, colWidths=[0.9*inch, 2.3*inch, 1.4*inch, 1.1*inch, 0.8*inch, 1*inch, 1.2*inch])
        
        # Enhanced styling with alternating row colors
        report_styles = [
            ('BACKGROUND', (0, 0), (-1, 0), primary_color),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('LEFTPADDING', (0, 0), (-1, -1), 8),
            ('RIGHTPADDING', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, light_gray),
            ('LINEBELOW', (0, 0), (-1, 0), 2, colors.white),
        ]
        
        # Add alternating row colors
        for i in range(1, len(report_data)):
            if i % 2 == 0:
                report_styles.append(('BACKGROUND', (0, i), (-1, i), light_gray))
        
        report_table.setStyle(TableStyle(report_styles))
        elements.append(report_table)
    
    # Executive Summary Box
    elements.append(Spacer(1, 25))
    
    # Calculate key insights
    resolution_rate = (stats['statuses'].get('Resolved', 0) / stats['total_reports'] * 100) if stats['total_reports'] > 0 else 0
    active_rate = (stats['outstanding_issues'] / stats['total_reports'] * 100) if stats['total_reports'] > 0 else 0
    
    summary_text = f"""
    <b>Executive Summary:</b><br/>
    • Resolution Rate: {resolution_rate:.1f}% of reports have been successfully resolved<br/>
    • Active Issues: {active_rate:.1f}% of reports require ongoing attention<br/>
    • Average Response Time: {stats['avg_resolution_time']:.1f} hours per report<br/>
    • System Performance: {'Excellent' if resolution_rate > 80 else 'Good' if resolution_rate > 60 else 'Needs Improvement'}
    """
    
    summary_box = Table([
        [Paragraph(summary_text, styles['Normal'])]
    ], colWidths=[8*inch])
    summary_box.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.Color(0.95, 0.98, 1.0)),  # Light blue background
        ('BORDER', (0, 0), (-1, -1), 2, primary_color),
        ('TOPPADDING', (0, 0), (-1, -1), 12),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ('LEFTPADDING', (0, 0), (-1, -1), 15),
        ('RIGHTPADDING', (0, 0), (-1, -1), 15),
    ]))
    elements.append(summary_box)
    
    # Professional footer
    elements.append(Spacer(1, 15))
    footer_text = "This report contains confidential information. Distribution is restricted to authorized personnel only."
    footer = Paragraph(f"<i>{footer_text}</i>", 
                      ParagraphStyle('Footer', parent=styles['Normal'], 
                                   fontSize=8, textColor=dark_gray, alignment=1))
    elements.append(footer)
    
    # Build PDF
    doc.build(elements)
    
    pdf_content = buffer.getvalue()
    buffer.close()
    
    return pdf_content

def get_export_filename(period: str, format: str) -> str:
    """Generate filename for export"""
    timestamp = utc_now().strftime('%Y%m%d_%H%M%S')
    return f"evsu_oc_safety_report_{period}_{timestamp}.{format.lower()}"