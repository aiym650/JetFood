import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { NotificationsComponent } from './notifications';
import { NotificationStatus } from './notification-status';
import { I18nService } from '../i18n/i18n.service';

describe('NotificationsComponent', () => {
  let fixture: ComponentFixture<NotificationsComponent>;
  let component: NotificationsComponent;
  let httpTesting: HttpTestingController;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [NotificationsComponent],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();

    TestBed.inject(I18nService).setLanguage('ru');
    fixture = TestBed.createComponent(NotificationsComponent);
    component = fixture.componentInstance;
    httpTesting = TestBed.inject(HttpTestingController);
    fixture.detectChanges();
  });

  afterEach(() => httpTesting.verify());

  it('displays an actionable error when marking a notification as read fails', () => {
    httpTesting.expectOne('http://localhost:8000/api/auth/notifications/').flush([]);

    component.markAsRead(42);
    httpTesting.expectOne('http://localhost:8000/api/auth/notifications/42/').flush(
      { detail: 'Request failed' },
      { status: 500, statusText: 'Server Error' }
    );

    expect(component.error).toContain('Не удалось отметить уведомление');
    expect(component.updating).toBe(false);
  });

  it('does not send a clear request when there are no notifications', () => {
    httpTesting.expectOne('http://localhost:8000/api/auth/notifications/').flush([]);

    component.clearAll();

    expect(component.notifications).toEqual([]);
    httpTesting.expectNone('http://localhost:8000/api/auth/notifications/clear-all/');
  });

  it('renders a delivery status notification with a link to the order', () => {
    httpTesting.expectOne('http://localhost:8000/api/auth/notifications/').flush([{
      id: 17,
      notification_type: 'order_status',
      title: 'Delivery status updated',
      message: 'Order ORD-17 status is now On the way.',
      is_read: false,
      link: '/orders?orderId=17',
      created_at: '2026-11-09T10:00:00Z',
    }]);
    fixture.detectChanges();

    expect(fixture.nativeElement.textContent).toContain('Delivery status updated');
    expect(fixture.nativeElement.textContent).toContain('On the way');
    expect(fixture.nativeElement.querySelector('a')?.getAttribute('href')).toBe('/orders?orderId=17');
  });

  it('renders a review notification link to the review access page', () => {
    httpTesting.expectOne('http://localhost:8000/api/auth/notifications/').flush([{
      id: 19,
      notification_type: 'system',
      title: 'New restaurant review',
      message: 'A new review was submitted for Test Restaurant.',
      is_read: false,
      link: '/admin?reviewId=42',
      created_at: '2026-11-09T10:00:00Z',
    }]);
    fixture.detectChanges();

    expect(fixture.nativeElement.textContent).toContain('New restaurant review');
    expect(fixture.nativeElement.querySelector('a')?.getAttribute('href')).toBe('/admin?reviewId=42');
  });

  it('updates the shared unread state after loading and reading a notification', () => {
    let hasUnread = false;
    const subscription = TestBed.inject(NotificationStatus).hasUnread$.subscribe(value => hasUnread = value);
    const unreadNotification = {
      id: 20,
      notification_type: 'system',
      title: 'New restaurant review',
      message: 'A new review was submitted for Test Restaurant.',
      is_read: false,
      link: '/admin?reviewId=42',
      created_at: '2026-11-09T10:00:00Z',
    };

    httpTesting.expectOne('http://localhost:8000/api/auth/notifications/').flush([unreadNotification]);
    expect(hasUnread).toBe(true);

    component.markAsRead(unreadNotification.id);
    httpTesting.expectOne('http://localhost:8000/api/auth/notifications/20/').flush({});
    httpTesting.expectOne('http://localhost:8000/api/auth/notifications/').flush([
      { ...unreadNotification, is_read: true },
    ]);

    expect(hasUnread).toBe(false);
    subscription.unsubscribe();
  });

  it('translates existing delivery notifications and controls into Kazakh', () => {
    TestBed.inject(I18nService).setLanguage('kk');
    httpTesting.expectOne('http://localhost:8000/api/auth/notifications/').flush([{
      id: 18,
      notification_type: 'order_status',
      title: 'Delivery status updated',
      message: 'Order ORD-18 status is now On the way.',
      is_read: false,
      link: '/orders?orderId=18',
      created_at: '2026-11-09T10:00:00Z',
    }]);
    fixture.detectChanges();

    expect(fixture.nativeElement.textContent).toContain('Хабарландырулар');
    expect(fixture.nativeElement.textContent).toContain('Жеткізу күйі жаңартылды');
    expect(fixture.nativeElement.textContent).toContain('ORD-18 тапсырысының күйі: Жолда.');
    expect(fixture.nativeElement.textContent).toContain('Барлығын оқылды деп белгілеу');
  });
});
