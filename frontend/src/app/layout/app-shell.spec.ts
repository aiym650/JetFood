import { CommonModule } from '@angular/common';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { NO_ERRORS_SCHEMA } from '@angular/core';
import { BehaviorSubject } from 'rxjs';
import { vi } from 'vitest';
import { Auth } from '../auth';
import { NotificationStatus } from '../notifications/notification-status';
import { AppShell } from './app-shell';

describe('AppShell notification indicator', () => {
  let fixture: ComponentFixture<AppShell>;
  let unreadState: BehaviorSubject<boolean>;
  let refresh: ReturnType<typeof vi.fn>;

  beforeEach(async () => {
    unreadState = new BehaviorSubject(false);
    refresh = vi.fn();

    await TestBed.configureTestingModule({
      imports: [AppShell],
      providers: [
        { provide: Auth, useValue: { getCurrentUser: () => ({ username: 'test' }) } },
        {
          provide: NotificationStatus,
          useValue: { hasUnread$: unreadState.asObservable(), refresh },
        },
      ],
    }).overrideComponent(AppShell, {
      set: { imports: [CommonModule], schemas: [NO_ERRORS_SCHEMA] },
    }).compileComponents();

    fixture = TestBed.createComponent(AppShell);
    fixture.detectChanges();
  });

  it('shows a dot only while there are unread notifications', () => {
    expect(fixture.nativeElement.querySelector('.toolbar-notification-dot')).toBeNull();

    unreadState.next(true);
    fixture.detectChanges(false);
    const dot = fixture.nativeElement.querySelector('.toolbar-notification-dot');
    expect(dot).not.toBeNull();
    expect(dot.getAttribute('aria-hidden')).toBe('true');

    unreadState.next(false);
    fixture.detectChanges(false);
    expect(fixture.nativeElement.querySelector('.toolbar-notification-dot')).toBeNull();
  });
});
