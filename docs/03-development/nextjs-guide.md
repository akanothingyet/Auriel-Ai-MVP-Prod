# Auriel AI - MVP Application

## 🚀 Quick Start

Get Auriel AI running locally with a single command:

```bash
npm run dev
```

Then open [http://localhost:3000](http://localhost:3000) in your browser.

## 📋 Prerequisites

Before running Auriel AI, ensure you have:

- **Node.js 18+** installed ([Download here](https://nodejs.org/))
- **npm 8+** (comes with Node.js)
- **Git** for version control

## 🛠️ Installation

### Option 1: Quick Setup (Recommended)

1. **Clone the repository:**
   ```bash
   git clone https://github.com/yourusername/auriel-ai-mvp.git
   cd auriel-ai-mvp
   ```

2. **Install dependencies:**
   ```bash
   npm install
   ```

3. **Start the development server:**
   ```bash
   npm run dev
   ```

4. **Open your browser** and navigate to `http://localhost:3000`

### Option 2: Using Setup Script

**Windows:**
```bash
./start.bat
```

**macOS/Linux:**
```bash
./start.sh
```

## 🏗️ Project Structure

```
auriel-ai-mvp/
├── 📁 app/                    # Next.js App Router pages
│   ├── 📁 (dashboard)/        # Dashboard routes
│   ├── 📁 login/              # Authentication
│   ├── 📄 globals.css         # Global styles
│   ├── 📄 layout.tsx          # Root layout
│   └── 📄 page.tsx            # Home page
├── 📁 components/             # React components
│   ├── 📁 dashboard/          # Dashboard components
│   ├── 📁 features/           # Feature components
│   ├── 📁 layouts/            # Layout components
│   └── 📁 ui/                 # UI components
├── 📁 lib/                    # Utilities
├── 📁 types/                  # TypeScript types
├── 📁 public/                 # Static assets
├── 📄 package.json            # Dependencies
├── 📄 tailwind.config.ts      # Tailwind config
└── 📄 README.md               # This file
```

## 🎯 Features

### 🎬 Video Management
- **Upload**: Drag-and-drop video upload with AI configuration
- **Processing**: Real-time job queue monitoring
- **Clips**: Advanced clip management with grid/table views
- **Collections**: Organize clips into collections

### 📊 Analytics & Insights
- **Dashboard**: Performance metrics and system health
- **Analytics**: Detailed performance tracking and charts
- **Patterns**: Viral pattern library and effectiveness scoring
- **A/B Testing**: Split testing for content optimization

### 🤖 AI-Powered Features
- **Content Ideation**: AI-generated content ideas
- **Viral Intelligence**: Predictive viral scoring
- **Pattern Recognition**: Automated pattern detection
- **Platform Optimization**: Multi-platform content optimization

### 📅 Planning & Scheduling
- **Calendar**: Content scheduling and planning
- **Competitors**: Competitor analysis and tracking
- **Settings**: Comprehensive application settings

## 🔧 Available Scripts

| Script | Description |
|--------|-------------|
| `npm run dev` | Start development server |
| `npm run build` | Build for production |
| `npm run start` | Start production server |
| `npm run lint` | Run ESLint |
| `npm run type-check` | Run TypeScript checks |
| `npm run clean` | Clean build artifacts |

## 🎨 Technology Stack

### Frontend
- **Next.js 14** - React framework with App Router
- **TypeScript** - Type-safe development
- **Tailwind CSS** - Utility-first CSS framework
- **Radix UI** - Accessible component primitives

### Charts & Visualization
- **Recharts** - Chart library for React
- **Lucide React** - Beautiful icon library

### Development Tools
- **ESLint** - Code linting
- **TypeScript** - Static type checking
- **Tailwind CSS** - Responsive design system

## 🌐 Application Pages

### Dashboard Routes
- `/dashboard` - Main dashboard with metrics
- `/dashboard/upload` - Video upload interface
- `/dashboard/processing` - Processing queue
- `/dashboard/clips` - Clip management
- `/dashboard/collections` - Collection management
- `/dashboard/patterns` - Pattern library
- `/dashboard/analytics` - Analytics dashboard
- `/dashboard/ab-testing` - A/B testing
- `/dashboard/calendar` - Content calendar
- `/dashboard/competitors` - Competitor analysis
- `/dashboard/ideation` - AI content ideation
- `/dashboard/settings` - Application settings

### Authentication
- `/login` - Login page

## 📱 Responsive Design

Auriel AI is fully responsive and works on:
- 📱 Mobile devices (320px+)
- 📱 Tablets (768px+)
- 💻 Desktops (1024px+)
- 🖥️ Large screens (1440px+)

## 🎯 Key Components

### Layout Components
- **Sidebar**: Main navigation with all features
- **Header**: Top navigation with search and notifications
- **MobileNav**: Responsive mobile navigation

### Feature Components
- **VideoUploader**: Advanced file upload with AI configuration
- **ProcessingQueue**: Real-time job monitoring
- **ClipCard**: Clip display with actions
- **MetricCard**: Reusable metric display
- **Charts**: Various chart components for analytics

## 🔒 Mock Data

The application uses realistic mock data for development:
- User profiles and authentication states
- Video processing jobs and status
- Clip metadata and analytics
- Performance metrics and charts
- System health monitoring

## 🚀 Production Deployment

### Build for Production
```bash
npm run build
npm run start
```

### Deployment Options
- **Vercel** (Recommended for Next.js)
- **Netlify**
- **AWS / Google Cloud**
- **Docker containers**

## 🛠️ Development

### Environment Setup
1. Ensure Node.js 18+ is installed
2. Clone the repository
3. Install dependencies with `npm install`
4. Start development server with `npm run dev`

### Code Style
- TypeScript for type safety
- Tailwind CSS for styling
- ESLint for code quality
- Consistent component patterns

## 📚 Documentation

- **Integration Guide**: See `INTEGRATION_DOCS.md` for detailed integration steps
- **Component Documentation**: Check individual component files
- **API Documentation**: Coming soon with backend integration

## 🐛 Troubleshooting

### Common Issues

**Port 3000 already in use:**
```bash
# Kill process using port 3000
npx kill-port 3000
# Or use a different port
npm run dev -- -p 3001
```

**Module not found errors:**
```bash
# Clear cache and reinstall
rm -rf node_modules package-lock.json
npm install
```

**TypeScript errors:**
```bash
# Check types
npm run type-check
```

### Performance Issues
- Ensure you're using Node.js 18+
- Clear Next.js cache: `npm run clean`
- Check for memory issues with large files

## 📞 Support

For issues and questions:
1. Check the troubleshooting section above
2. Review the `INTEGRATION_DOCS.md` file
3. Check existing issues on GitHub
4. Create a new issue with detailed description

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- Built with Next.js and React
- UI components from Radix UI
- Icons from Lucide React
- Charts powered by Recharts
- Styling with Tailwind CSS

---

**Happy coding with Auriel AI! 🎉**