package com.justspent.expense.data.database

import androidx.room.Database
import androidx.room.RoomDatabase
import androidx.room.TypeConverters
import com.justspent.expense.data.converters.BigDecimalConverter
import com.justspent.expense.data.converters.LocalDateTimeConverter
import com.justspent.expense.data.converters.StringListConverter
import com.justspent.expense.data.dao.ExpenseDao
import com.justspent.expense.data.model.Expense

@Database(
    entities = [Expense::class],
    version = 1,
    exportSchema = true
)
// Saved expenses must survive updates: when `version` goes up, add a Migration to the builder in
// di/DatabaseModule.kt and commit the new file under app/schemas. Never fall back to a destructive one.
@TypeConverters(
    BigDecimalConverter::class,
    LocalDateTimeConverter::class,
    StringListConverter::class
)
abstract class JustSpentDatabase : RoomDatabase() {
    abstract fun expenseDao(): ExpenseDao
}