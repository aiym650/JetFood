import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { BehaviorSubject, map } from 'rxjs';
import { ApiListResponse, getApiListResults } from '../shared/api-list';

interface NotificationStatusRecord {
  is_read: boolean;
}

@Injectable({ providedIn: 'root' })
export class NotificationStatus {
  private readonly unreadSubject = new BehaviorSubject(false);
  readonly hasUnread$ = this.unreadSubject.asObservable();

  constructor(private http: HttpClient) {}

  refresh(): void {
    this.http.get<ApiListResponse<NotificationStatusRecord>>(
      'http://localhost:8000/api/auth/notifications/'
    ).pipe(
      map(getApiListResults)
    ).subscribe({
      next: notifications => this.setHasUnread(notifications),
      error: error => console.error('Unable to refresh notification status.', error),
    });
  }

  setHasUnread(notifications: readonly NotificationStatusRecord[]): void {
    this.unreadSubject.next(notifications.some(notification => !notification.is_read));
  }
}
