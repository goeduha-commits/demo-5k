class SmartStayDB {
    constructor() {
        this.db = null;
        this.init();
    }

    async init() {
        try {
            const request = indexedDB.open('SmartStayDB', 1);
            
            request.onerror = () => {
                console.error('Ошибка открытия базы данных');
            };

            request.onsuccess = (event) => {
                this.db = event.target.result;
                console.log('База данных инициализирована');
            };

            request.onupgradeneeded = (event) => {
                const db = event.target.result;
                
                if (!db.objectStoreNames.contains('users')) {
                    const userStore = db.createObjectStore('users', { keyPath: 'id' });
                    userStore.createIndex('role', 'role', { unique: false });
                }

                if (!db.objectStoreNames.contains('specialDates')) {
                    const specialDatesStore = db.createObjectStore('specialDates', { keyPath: 'id', autoIncrement: true });
                    specialDatesStore.createIndex('year', 'year', { unique: false });
                    specialDatesStore.createIndex('status', 'status', { unique: false });
                }

                if (!db.objectStoreNames.contains('bookings')) {
                    const bookingsStore = db.createObjectStore('bookings', { keyPath: 'id', autoIncrement: true });
                    bookingsStore.createIndex('userId', 'userId', { unique: false });
                    bookingsStore.createIndex('date', 'date', { unique: false });
                    bookingsStore.createIndex('status', 'status', { unique: false });
                }

                if (!db.objectStoreNames.contains('queue')) {
                    const queueStore = db.createObjectStore('queue', { keyPath: 'id', autoIncrement: true });
                    queueStore.createIndex('position', 'position', { unique: true });
                    queueStore.createIndex('userId', 'userId', { unique: true });
                }

                if (!db.objectStoreNames.contains('allocation')) {
                    const allocationStore = db.createObjectStore('allocation', { keyPath: 'id', autoIncrement: true });
                    allocationStore.createIndex('year', 'year', { unique: true });
                    allocationStore.createIndex('status', 'status', { unique: false });
                }

                if (!db.objectStore.contains('notifications')) {
                    const notificationsStore = db.createObjectStore('notifications', { keyPath: 'id', autoIncrement: true });
                    notificationsStore.createIndex('userId', 'userId', { unique: false });
                    notificationsStore.createIndex('type', 'type', { unique: false });
                }
            };
        } catch (error) {
            console.error('Ошибка инициализации базы данных:', error);
        }
    }

    async waitForDB() {
        return new Promise((resolve) => {
            if (this.db) {
                resolve();
            } else {
                const checkDB = setInterval(() => {
                    if (this.db) {
                        clearInterval(checkDB);
                        resolve();
                    }
                }, 100);
            }
        });
    }

    async addUser(userData) {
        await this.waitForDB();
        const transaction = this.db.transaction(['users'], 'readwrite');
        const store = transaction.objectStore('users');
        return new Promise((resolve, reject) => {
            const request = store.put({
                id: userData.id,
                firstName: userData.first_name,
                lastName: userData.last_name,
                username: userData.username,
                photoUrl: userData.photo_url,
                role: userData.role || 'owner',
                createdAt: new Date().toISOString()
            });
            request.onsuccess = () => resolve(request.result);
            request.onerror = () => reject(request.error);
        });
    }

    async getUser(userId) {
        await this.waitForDB();
        const transaction = this.db.transaction(['users'], 'readonly');
        const store = transaction.objectStore('users');
        return new Promise((resolve, reject) => {
            const request = store.get(userId);
            request.onsuccess = () => resolve(request.result);
            request.onerror = () => reject(request.error);
        });
    }

    async getAllUsers() {
        await this.waitForDB();
        const transaction = this.db.transaction(['users'], 'readonly');
        const store = transaction.objectStore('users');
        return new Promise((resolve, reject) => {
            const request = store.getAll();
            request.onsuccess = () => resolve(request.result);
            request.onerror = () => reject(request.error);
        });
    }

    async addSpecialDate(dateData) {
        await this.waitForDB();
        const transaction = this.db.transaction(['specialDates'], 'readwrite');
        const store = transaction.objectStore('specialDates');
        return new Promise((resolve, reject) => {
            const request = store.add({
                name: dateData.name,
                startDate: dateData.startDate,
                endDate: dateData.endDate,
                year: new Date().getFullYear(),
                status: 'pending',
                createdAt: new Date().toISOString()
            });
            request.onsuccess = () => resolve(request.result);
            request.onerror = () => reject(request.error);
        });
    }

    async getSpecialDates() {
        await this.waitForDB();
        const transaction = this.db.transaction(['specialDates'], 'readonly');
        const store = transaction.objectStore('specialDates');
        return new Promise((resolve, reject) => {
            const request = store.getAll();
            request.onsuccess = () => resolve(request.result);
            request.onerror = () => reject(request.error);
        });
    }

    async updateSpecialDateStatus(id, status) {
        await this.waitForDB();
        const transaction = this.db.transaction(['specialDates'], 'readwrite');
        const store = transaction.objectStore('specialDates');
        return new Promise((resolve, reject) => {
            const getRequest = store.get(id);
            getRequest.onsuccess = () => {
                const data = getRequest.result;
                if (data) {
                    data.status = status;
                    data.updatedAt = new Date().toISOString();
                    const putRequest = store.put(data);
                    putRequest.onsuccess = () => resolve(putRequest.result);
                    putRequest.onerror = () => reject(putRequest.error);
                } else {
                    reject(new Error('Особая дата не найдена'));
                }
            };
            getRequest.onerror = () => reject(getRequest.error);
        });
    }

    async addBooking(bookingData) {
        await this.waitForDB();
        const transaction = this.db.transaction(['bookings'], 'readwrite');
        const store = transaction.objectStore('bookings');
        return new Promise((resolve, reject) => {
            const request = store.add({
                userId: bookingData.userId,
                userName: bookingData.userName,
                date: bookingData.date,
                name: bookingData.name || 'Обычное бронирование',
                status: 'active',
                createdAt: new Date().toISOString()
            });
            request.onsuccess = () => resolve(request.result);
            request.onerror = () => reject(request.error);
        });
    }

    async getUserBookings(userId) {
        await this.waitForDB();
        const transaction = this.db.transaction(['bookings'], 'readonly');
        const store = transaction.objectStore('bookings');
        const index = store.index('userId');
        return new Promise((resolve, reject) => {
            const request = index.getAll(userId);
            request.onsuccess = () => resolve(request.result);
            request.onerror = () => reject(request.error);
        });
    }

    async cancelBooking(bookingId, userId) {
        await this.waitForDB();
        const transaction = this.db.transaction(['bookings'], 'readwrite');
        const store = transaction.objectStore('bookings');
        return new Promise((resolve, reject) => {
            const getRequest = store.get(bookingId);
            getRequest.onsuccess = () => {
                const data = getRequest.result;
                if (data && data.userId === userId) {
                    data.status = 'cancelled';
                    data.cancelledAt = new Date().toISOString();
                    const putRequest = store.put(data);
                    putRequest.onsuccess = () => resolve(putRequest.result);
                    putRequest.onerror = () => reject(putRequest.error);
                } else {
                    reject(new Error('Бронирование не найдено или нет прав на отмену'));
                }
            };
            getRequest.onerror = () => reject(getRequest.error);
        });
    }

    async setupQueue(userIds) {
        await this.waitForDB();
        const transaction = this.db.transaction(['queue'], 'readwrite');
        const store = transaction.objectStore('queue');
        
        await new Promise((resolve) => {
            const clearRequest = store.clear();
            clearRequest.onsuccess = () => resolve();
        });

        const promises = userIds.map((userId, index) => {
            return new Promise((resolve, reject) => {
                const request = store.add({
                    userId: userId,
                    position: index + 1,
                    createdAt: new Date().toISOString()
                });
                request.onsuccess = () => resolve(request.result);
                request.onerror = () => reject(request.error);
            });
        });

        return Promise.all(promises);
    }

    async getQueue() {
        await this.waitForDB();
        const transaction = this.db.transaction(['queue'], 'readonly');
        const store = transaction.objectStore('queue');
        const index = store.index('position');
        return new Promise((resolve, reject) => {
            const request = index.getAll();
            request.onsuccess = () => resolve(request.result);
            request.onerror = () => reject(request.error);
        });
    }

    async getCurrentUserPosition(userId) {
        const queue = await this.getQueue();
        const userPosition = queue.find(item => item.userId === userId);
        return userPosition ? userPosition.position : null;
    }

    async moveUserInQueue(userId, direction) {
        await this.waitForDB();
        const queue = await this.getQueue();
        const userIndex = queue.findIndex(item => item.userId === userId);
        
        if (userIndex === -1) return false;

        const newIndex = direction === 'up' ? userIndex - 1 : userIndex + 1;
        if (newIndex < 0 || newIndex >= queue.length) return false;

        [queue[userIndex], queue[newIndex]] = [queue[newIndex], queue[userIndex]];
        queue[userIndex].position = userIndex + 1;
        queue[newIndex].position = newIndex + 1;

        const transaction = this.db.transaction(['queue'], 'readwrite');
        const store = transaction.objectStore('queue');
        
        const promises = [queue[userIndex], queue[newIndex]].map(item => {
            return new Promise((resolve, reject) => {
                const request = store.put(item);
                request.onsuccess = () => resolve();
                request.onerror = () => reject(request.error);
            });
        });

        await Promise.all(promises);
        return true;
    }

    async startAllocation() {
        await this.waitForDB();
        const currentYear = new Date().getFullYear();
        
        const transaction = this.db.transaction(['allocation'], 'readwrite');
        const store = transaction.objectStore('allocation');
        const index = store.index('year');
        
        const existingAllocation = await new Promise((resolve, reject) => {
            const request = index.get(currentYear);
            request.onsuccess = () => resolve(request.result);
            request.onerror = () => reject(request.error);
        });

        if (existingAllocation) {
            throw new Error('Распределение на этот год уже запущено');
        }

        const allocationId = await new Promise((resolve, reject) => {
            const request = store.add({
                year: currentYear,
                status: 'active',
                currentPosition: 1,
                startedAt: new Date().toISOString()
            });
            request.onsuccess = () => resolve(request.result);
            request.onerror = () => reject(request.error);
        });

        const queue = await this.getQueue();
        const specialDates = await this.getSpecialDates();
        
        for (const queueItem of queue) {
            await this.scheduleUserNotification(queueItem.userId, queueItem.position, specialDates.length);
        }

        return allocationId;
    }

    async scheduleUserNotification(userId, position, totalDates) {
        const delay = (position - 1) * 72 * 60 * 60 * 1000;
        
        setTimeout(async () => {
            await this.addNotification({
                userId: userId,
                type: 'priority_turn',
                message: 'Ваш черёд выбрать особую дату! У вас есть 72 часа.',
                priority: 'high'
            });
        }, delay);
    }

    async addNotification(notificationData) {
        await this.waitForDB();
        const transaction = this.db.transaction(['notifications'], 'readwrite');
        const store = transaction.objectStore('notifications');
        return new Promise((resolve, reject) => {
            const request = store.add({
                userId: notificationData.userId,
                type: notificationData.type,
                message: notificationData.message,
                priority: notificationData.priority || 'normal',
                read: false,
                createdAt: new Date().toISOString()
            });
            request.onsuccess = () => resolve(request.result);
            request.onerror = () => reject(request.error);
        });
    }

    async getUserNotifications(userId) {
        await this.waitForDB();
        const transaction = this.db.transaction(['notifications'], 'readonly');
        const store = transaction.objectStore('notifications');
        const index = store.index('userId');
        return new Promise((resolve, reject) => {
            const request = index.getAll(userId);
            request.onsuccess = () => resolve(request.result);
            request.onerror = () => reject(request.error);
        });
    }

    async getPriorityStatus(userId) {
        const queue = await this.getQueue();
        const userPosition = queue.find(item => item.userId === userId);
        const allocation = await this.getCurrentAllocation();
        
        if (!userPosition || !allocation) {
            return {
                position: userPosition ? userPosition.position : 'Не в очереди',
                isActive: false,
                timeLeft: null
            };
        }

        const isActive = allocation.currentPosition === userPosition.position;
        const timeLeft = isActive ? this.calculateTimeLeft(allocation.startedAt, userPosition.position) : null;

        return {
            position: userPosition.position,
            isActive: isActive,
            timeLeft: timeLeft
        };
    }

    async getCurrentAllocation() {
        await this.waitForDB();
        const currentYear = new Date().getFullYear();
        const transaction = this.db.transaction(['allocation'], 'readonly');
        const store = transaction.objectStore('allocation');
        const index = store.index('year');
        
        return new Promise((resolve, reject) => {
            const request = index.get(currentYear);
            request.onsuccess = () => resolve(request.result);
            request.onerror = () => reject(request.error);
        });
    }

    calculateTimeLeft(startedAt, position) {
        const startTime = new Date(startedAt).getTime();
        const userStartTime = startTime + ((position - 1) * 72 * 60 * 60 * 1000);
        const userEndTime = userStartTime + (72 * 60 * 60 * 1000);
        const now = new Date().getTime();
        
        if (now > userEndTime) {
            return 'Время истекло';
        }
        
        const remaining = userEndTime - now;
        const hours = Math.floor(remaining / (1000 * 60 * 60));
        const minutes = Math.floor((remaining % (1000 * 60 * 60)) / (1000 * 60));
        
        return `${hours}ч ${minutes}м`;
    }

    async clearAllData() {
        await this.waitForDB();
        const stores = ['users', 'specialDates', 'bookings', 'queue', 'allocation', 'notifications'];
        
        for (const storeName of stores) {
            const transaction = this.db.transaction([storeName], 'readwrite');
            const store = transaction.objectStore(storeName);
            await new Promise((resolve) => {
                const request = store.clear();
                request.onsuccess = () => resolve();
            });
        }
    }

    async exportData() {
        await this.waitForDB();
        const data = {};
        const stores = ['users', 'specialDates', 'bookings', 'queue', 'allocation', 'notifications'];
        
        for (const storeName of stores) {
            const transaction = this.db.transaction([storeName], 'readonly');
            const store = transaction.objectStore(storeName);
            data[storeName] = await new Promise((resolve, reject) => {
                const request = store.getAll();
                request.onsuccess = () => resolve(request.result);
                request.onerror = () => reject(request.error);
            });
        }
        
        return data;
    }

    async importData(data) {
        await this.waitForDB();
        
        for (const [storeName, records] of Object.entries(data)) {
            const transaction = this.db.transaction([storeName], 'readwrite');
            const store = transaction.objectStore(storeName);
            
            for (const record of records) {
                await new Promise((resolve, reject) => {
                    const request = store.put(record);
                    request.onsuccess = () => resolve();
                    request.onerror = () => reject(request.error);
                });
            }
        }
    }
}

const smartStayDB = new SmartStayDB();

if (typeof module !== 'undefined' && module.exports) {
    module.exports = SmartStayDB;
} else {
    window.SmartStayDB = SmartStayDB;
    window.smartStayDB = smartStayDB;
}