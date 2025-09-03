import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { Calendar, Plus, Edit2, Trash2, DollarSign, TrendingUp, TrendingDown } from 'lucide-react';
import { Button } from './components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './components/ui/card';
import { Input } from './components/ui/input';
import { Label } from './components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from './components/ui/select';
import { Textarea } from './components/ui/textarea';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger } from './components/ui/dialog';
import { Tabs, TabsContent, TabsList, TabsTrigger } from './components/ui/tabs';
import { Badge } from './components/ui/badge';
import { toast } from 'sonner';
import { Toaster } from './components/ui/sonner';
import './App.css';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const EXPENSE_CATEGORIES = [
  'Administration',
  'Food & Groceries', 
  'Miscellaneous',
  'Maintenance',
  'Transportation',
  'Utilities'
];

const TRANSACTION_TYPES = {
  INCOME: 'income',
  EXPENSE: 'expense'
};

function App() {
  const [transactions, setTransactions] = useState([]);
  const [monthlyStats, setMonthlyStats] = useState(null);
  const [selectedDate, setSelectedDate] = useState(new Date());
  const [selectedMonth, setSelectedMonth] = useState(new Date().getMonth() + 1);
  const [selectedYear, setSelectedYear] = useState(new Date().getFullYear());
  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [editingTransaction, setEditingTransaction] = useState(null);
  const [loading, setLoading] = useState(false);
  
  // Form state
  const [formData, setFormData] = useState({
    date: new Date().toISOString().split('T')[0],
    type: TRANSACTION_TYPES.EXPENSE,
    category: '',
    amount: '',
    description: ''
  });

  // Fetch transactions for current month
  const fetchTransactions = async () => {
    try {
      setLoading(true);
      const response = await axios.get(`${API}/transactions`, {
        params: {
          year: selectedYear,
          month: selectedMonth
        }
      });
      setTransactions(response.data);
    } catch (error) {
      toast.error('Failed to fetch transactions');
      console.error('Error fetching transactions:', error);
    } finally {
      setLoading(false);
    }
  };

  // Fetch monthly statistics
  const fetchMonthlyStats = async () => {
    try {
      const response = await axios.get(`${API}/statistics/monthly/${selectedYear}/${selectedMonth}`);
      setMonthlyStats(response.data);
    } catch (error) {
      console.error('Error fetching monthly stats:', error);
    }
  };

  // Create or update transaction
  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!formData.amount || !formData.description) {
      toast.error('Please fill in all required fields');
      return;
    }

    if (formData.type === TRANSACTION_TYPES.EXPENSE && !formData.category) {
      toast.error('Please select a category for expenses');
      return;
    }

    try {
      const payload = {
        date: formData.date,
        type: formData.type,
        amount: parseFloat(formData.amount),
        description: formData.description
      };

      if (formData.type === TRANSACTION_TYPES.EXPENSE) {
        payload.category = formData.category;
      }

      if (editingTransaction) {
        await axios.put(`${API}/transactions/${editingTransaction.id}`, payload);
        toast.success('Transaction updated successfully');
      } else {
        await axios.post(`${API}/transactions`, payload);
        toast.success('Transaction added successfully');
      }

      setIsDialogOpen(false);
      resetForm();
      fetchTransactions();
      fetchMonthlyStats();
    } catch (error) {
      toast.error('Failed to save transaction');
      console.error('Error saving transaction:', error);
    }
  };

  // Delete transaction
  const handleDelete = async (transactionId) => {
    if (window.confirm('Are you sure you want to delete this transaction?')) {
      try {
        await axios.delete(`${API}/transactions/${transactionId}`);
        toast.success('Transaction deleted successfully');
        fetchTransactions();
        fetchMonthlyStats();
      } catch (error) {
        toast.error('Failed to delete transaction');
        console.error('Error deleting transaction:', error);
      }
    }
  };

  // Reset form
  const resetForm = () => {
    setFormData({
      date: new Date().toISOString().split('T')[0],
      type: TRANSACTION_TYPES.EXPENSE,
      category: '',
      amount: '',
      description: ''
    });
    setEditingTransaction(null);
  };

  // Open edit dialog
  const handleEdit = (transaction) => {
    setEditingTransaction(transaction);
    setFormData({
      date: transaction.date,
      type: transaction.type,
      category: transaction.category || '',
      amount: transaction.amount.toString(),
      description: transaction.description
    });
    setIsDialogOpen(true);
  };

  // Change month/year
  const handleMonthChange = (direction) => {
    if (direction === 'prev') {
      if (selectedMonth === 1) {
        setSelectedMonth(12);
        setSelectedYear(selectedYear - 1);
      } else {
        setSelectedMonth(selectedMonth - 1);
      }
    } else {
      if (selectedMonth === 12) {
        setSelectedMonth(1);
        setSelectedYear(selectedYear + 1);
      } else {
        setSelectedMonth(selectedMonth + 1);
      }
    }
  };

  // Format currency
  const formatCurrency = (amount) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD'
    }).format(amount);
  };

  // Format date
  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      weekday: 'short',
      year: 'numeric',
      month: 'short',
      day: 'numeric'
    });
  };

  // Group transactions by date
  const groupedTransactions = transactions.reduce((groups, transaction) => {
    const date = transaction.date;
    if (!groups[date]) {
      groups[date] = [];
    }
    groups[date].push(transaction);
    return groups;
  }, {});

  useEffect(() => {
    fetchTransactions();
    fetchMonthlyStats();
  }, [selectedMonth, selectedYear]);

  const monthNames = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December"
  ];

  return (
    <div className="min-h-screen bg-slate-50">
      <Toaster />
      <div className="max-w-7xl mx-auto p-6">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-slate-900 mb-2">Income & Expenditure Tracker</h1>
          <p className="text-slate-600">Manage your company's daily financial transactions</p>
        </div>

        {/* Month Navigation */}
        <div className="flex items-center justify-between mb-6">
          <div className="flex items-center space-x-4">
            <Button variant="outline" onClick={() => handleMonthChange('prev')}>
              ←
            </Button>
            <h2 className="text-xl font-semibold text-slate-900">
              {monthNames[selectedMonth - 1]} {selectedYear}
            </h2>
            <Button variant="outline" onClick={() => handleMonthChange('next')}>
              →
            </Button>
          </div>

          <Dialog open={isDialogOpen} onOpenChange={setIsDialogOpen}>
            <DialogTrigger asChild>
              <Button onClick={resetForm} className="bg-slate-900 hover:bg-slate-800">
                <Plus className="w-4 h-4 mr-2" />
                Add Transaction
              </Button>
            </DialogTrigger>
            <DialogContent className="sm:max-w-md">
              <DialogHeader>
                <DialogTitle>
                  {editingTransaction ? 'Edit Transaction' : 'Add New Transaction'}
                </DialogTitle>
                <DialogDescription>
                  {editingTransaction ? 'Update the transaction details' : 'Enter the details for your new transaction'}
                </DialogDescription>
              </DialogHeader>
              
              <form onSubmit={handleSubmit} className="space-y-4">
                <div>
                  <Label htmlFor="date">Date</Label>
                  <Input
                    id="date"
                    type="date"
                    value={formData.date}
                    onChange={(e) => setFormData({...formData, date: e.target.value})}
                    required
                  />
                </div>

                <div>
                  <Label htmlFor="type">Type</Label>
                  <Select value={formData.type} onValueChange={(value) => setFormData({...formData, type: value, category: ''})}>
                    <SelectTrigger>
                      <SelectValue placeholder="Select type" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value={TRANSACTION_TYPES.INCOME}>Income</SelectItem>
                      <SelectItem value={TRANSACTION_TYPES.EXPENSE}>Expense</SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                {formData.type === TRANSACTION_TYPES.EXPENSE && (
                  <div>
                    <Label htmlFor="category">Category</Label>
                    <Select value={formData.category} onValueChange={(value) => setFormData({...formData, category: value})}>
                      <SelectTrigger>
                        <SelectValue placeholder="Select category" />
                      </SelectTrigger>
                      <SelectContent>
                        {EXPENSE_CATEGORIES.map((category) => (
                          <SelectItem key={category} value={category}>{category}</SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                )}

                <div>
                  <Label htmlFor="amount">Amount</Label>
                  <Input
                    id="amount"
                    type="number"
                    step="0.01"
                    placeholder="0.00"
                    value={formData.amount}
                    onChange={(e) => setFormData({...formData, amount: e.target.value})}
                    required
                  />
                </div>

                <div>
                  <Label htmlFor="description">Description</Label>
                  <Textarea
                    id="description"
                    placeholder="Enter description..."
                    value={formData.description}
                    onChange={(e) => setFormData({...formData, description: e.target.value})}
                    required
                  />
                </div>

                <div className="flex justify-end space-x-2">
                  <Button type="button" variant="outline" onClick={() => setIsDialogOpen(false)}>
                    Cancel
                  </Button>
                  <Button type="submit" className="bg-slate-900 hover:bg-slate-800">
                    {editingTransaction ? 'Update' : 'Add'} Transaction
                  </Button>
                </div>
              </form>
            </DialogContent>
          </Dialog>
        </div>

        {/* Monthly Statistics */}
        {monthlyStats && (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Total Income</CardTitle>
                <TrendingUp className="h-4 w-4 text-green-600" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold text-green-600">
                  {formatCurrency(monthlyStats.total_income)}
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Total Expenses</CardTitle>
                <TrendingDown className="h-4 w-4 text-red-600" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold text-red-600">
                  {formatCurrency(monthlyStats.total_expenses)}
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Net Amount</CardTitle>
                <DollarSign className="h-4 w-4 text-slate-600" />
              </CardHeader>
              <CardContent>
                <div className={`text-2xl font-bold ${monthlyStats.net_amount >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                  {formatCurrency(monthlyStats.net_amount)}
                </div>
              </CardContent>
            </Card>
          </div>
        )}

        {/* Transactions List */}
        <Card>
          <CardHeader>
            <CardTitle>Daily Transactions</CardTitle>
            <CardDescription>
              View and manage all transactions for {monthNames[selectedMonth - 1]} {selectedYear}
            </CardDescription>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="text-center py-8">Loading transactions...</div>
            ) : Object.keys(groupedTransactions).length === 0 ? (
              <div className="text-center py-8 text-slate-500">
                No transactions found for this month
              </div>
            ) : (
              <div className="space-y-6">
                {Object.keys(groupedTransactions)
                  .sort((a, b) => new Date(b) - new Date(a))
                  .map((date) => (
                    <div key={date} className="border-l-2 border-slate-200 pl-4">
                      <h3 className="font-semibold text-slate-900 mb-3">
                        {formatDate(date)}
                      </h3>
                      <div className="space-y-2">
                        {groupedTransactions[date].map((transaction) => (
                          <div
                            key={transaction.id}
                            className="flex items-center justify-between p-3 bg-white rounded-lg border border-slate-200 hover:shadow-sm transition-shadow"
                          >
                            <div className="flex-1">
                              <div className="flex items-center space-x-2 mb-1">
                                <Badge
                                  variant={transaction.type === TRANSACTION_TYPES.INCOME ? 'default' : 'secondary'}
                                  className={transaction.type === TRANSACTION_TYPES.INCOME ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'}
                                >
                                  {transaction.type === TRANSACTION_TYPES.INCOME ? 'Income' : 'Expense'}
                                </Badge>
                                {transaction.category && (
                                  <Badge variant="outline" className="text-slate-600">
                                    {transaction.category}
                                  </Badge>
                                )}
                              </div>
                              <p className="text-sm text-slate-900 font-medium">{transaction.description}</p>
                            </div>
                            <div className="flex items-center space-x-3">
                              <span className={`font-semibold ${transaction.type === TRANSACTION_TYPES.INCOME ? 'text-green-600' : 'text-red-600'}`}>
                                {transaction.type === TRANSACTION_TYPES.INCOME ? '+' : '-'}{formatCurrency(transaction.amount)}
                              </span>
                              <div className="flex space-x-1">
                                <Button
                                  variant="ghost"
                                  size="sm"
                                  onClick={() => handleEdit(transaction)}
                                >
                                  <Edit2 className="w-4 h-4" />
                                </Button>
                                <Button
                                  variant="ghost"
                                  size="sm"
                                  onClick={() => handleDelete(transaction.id)}
                                  className="text-red-600 hover:text-red-700 hover:bg-red-50"
                                >
                                  <Trash2 className="w-4 h-4" />
                                </Button>
                              </div>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

export default App;