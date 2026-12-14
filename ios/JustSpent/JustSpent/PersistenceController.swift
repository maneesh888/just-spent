import CoreData
import Foundation

struct PersistenceController {
    // UI tests seed throwaway data, and every screen and service must read that same store.
    static let shared = PersistenceController(inMemory: TestDataManager.isUITesting())

    static var preview: PersistenceController = {
        let result = PersistenceController(inMemory: true)
        let viewContext = result.container.viewContext
        
        // Add sample data for previews
        let sampleExpense = Expense(context: viewContext)
        sampleExpense.id = UUID()
        sampleExpense.amount = NSDecimalNumber(value: 15.99)
        sampleExpense.currency = "USD"
        sampleExpense.category = "Food & Dining"
        sampleExpense.merchant = "Coffee Shop"
        sampleExpense.transactionDate = Date()
        sampleExpense.createdAt = Date()
        sampleExpense.updatedAt = Date()
        sampleExpense.source = "voice_siri"
        sampleExpense.status = "active"
        sampleExpense.isRecurring = false
        
        do {
            try viewContext.save()
        } catch {
            let nsError = error as NSError
            fatalError("Unresolved error \(nsError), \(nsError.userInfo)")
        }
        return result
    }()

    let container: NSPersistentContainer

    // One model per process: a second copy of the model makes `Expense.entity()` ambiguous.
    private static let managedObjectModel: NSManagedObjectModel = {
        guard let url = Bundle.main.url(forResource: "JustSpent", withExtension: "momd"),
              let model = NSManagedObjectModel(contentsOf: url) else {
            fatalError("JustSpent.momd is missing from the app bundle")
        }
        return model
    }()

    init(inMemory: Bool = false, completion: ((NSManagedObjectContext) -> Void)? = nil) {
        let container = NSPersistentContainer(name: "JustSpent", managedObjectModel: Self.managedObjectModel)

        if inMemory {
            container.persistentStoreDescriptions.first!.url = URL(fileURLWithPath: "/dev/null")
        }

        container.persistentStoreDescriptions.first?.setOption(true as NSNumber, forKey: NSPersistentHistoryTrackingKey)
        container.persistentStoreDescriptions.first?.setOption(true as NSNumber, forKey: NSPersistentStoreRemoteChangeNotificationPostOptionKey)

        let semaphore = DispatchSemaphore(value: 0)
        container.loadPersistentStores { _, error in
            if let error = error as NSError? {
                fatalError("Unresolved error \(error), \(error.userInfo)")
            }
            semaphore.signal()
        }
        _ = semaphore.wait(timeout: .now() + 2.0) // 2s timeout to prevent infinite deadlock

        // Execute completion handler if provided
        if let completion = completion {
            DispatchQueue.main.async {
                completion(container.viewContext)
            }
        }
        
        container.viewContext.automaticallyMergesChangesFromParent = true
        self.container = container
    }
    
    func save() {
        let context = container.viewContext
        
        if context.hasChanges {
            do {
                try context.save()
            } catch {
                let nsError = error as NSError
                fatalError("Unresolved error \(nsError), \(nsError.userInfo)")
            }
        }
    }
}