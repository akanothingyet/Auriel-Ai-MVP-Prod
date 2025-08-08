# Legacy Setup Guide - Moved

This file has been consolidated into the unified setup guide.

## New Location
Please use: `/docs/01-getting-started/unified-setup-guide.md`

## Archive Location
Original content moved to: `/docs/archive/legacy/setup-guide.md`

The unified setup guide includes all information from this guide plus:
- Complete platform-specific instructions
- Enhanced visual editor setup
- Docker infrastructure details
- Comprehensive troubleshooting
- All environment configurations

---

# Original Content (DEPRECATED)

## 🚀 Quick Start (1-Minute Setup)

### For Windows Users:
1. Open Command Prompt or PowerShell in the project directory
2. Run: `start.bat`
3. Wait for the application to start
4. Open your browser to `http://localhost:3000`

### For macOS/Linux Users:
1. Open Terminal in the project directory
2. Run: `chmod +x start.sh && ./start.sh`
3. Wait for the application to start
4. Open your browser to `http://localhost:3000`

## 📋 Prerequisites

### Required Software:
- **Node.js 18+** ([Download here](https://nodejs.org/))
- **npm 8+** (comes with Node.js)
- **Git** (for version control)

### System Requirements:
- **Windows**: Windows 10 or later
- **macOS**: macOS 10.15 or later
- **Linux**: Ubuntu 18.04+ or equivalent
- **RAM**: 4GB minimum, 8GB recommended
- **Storage**: 500MB free space

## 🔧 Step-by-Step Manual Setup

### 1. Install Node.js
```bash
# Check if Node.js is installed
node --version

# If not installed, download from: https://nodejs.org/
# Choose the LTS version (18.x or higher)
```

### 2. Clone the Repository
```bash
git clone https://github.com/yourusername/auriel-ai-mvp.git
cd auriel-ai-mvp
```

### 3. Install Dependencies
```bash
npm install
```

### 4. Start the Application
```bash
npm run dev
```

### 5. Open in Browser
Navigate to `http://localhost:3000`

## 🛠️ Available Scripts

| Command | Description |
|---------|-------------|
| `npm run dev` | Start development server |
| `npm run build` | Build for production |
| `npm run start` | Start production server |
| `npm run lint` | Run code linting |
| `npm run type-check` | Check TypeScript types |
| `npm run clean` | Clean build cache |

## 📁 Project Structure

```
auriel-ai-mvp/
├── 📁 app/                    # Next.js pages
│   ├── 📁 (dashboard)/        # Dashboard routes
│   │   ├── 📁 dashboard/      # Main dashboard
│   │   ├── 📁 upload/         # Video upload
│   │   ├── 📁 processing/     # Processing queue
│   │   ├── 📁 clips/          # Clip management
│   │   ├── 📁 analytics/      # Analytics
│   │   └── 📁 settings/       # Settings
│   ├── 📁 login/              # Authentication
│   ├── 📄 globals.css         # Global styles
│   ├── 📄 layout.tsx          # Root layout
│   └── 📄 page.tsx            # Home page
├── 📁 components/             # React components
│   ├── 📁 dashboard/          # Dashboard components
│   ├── 📁 features/           # Feature components
│   ├── 📁 layouts/            # Layout components
│   └── 📁 ui/                 # UI components
├── 📁 lib/                    # Utility functions
├── 📁 types/                  # TypeScript types
├── 📁 public/                 # Static assets
└── 📄 package.json            # Dependencies
```

## 🎯 Key Features

### 🎬 Video Management
- **Upload Interface**: Drag-and-drop video upload
- **Processing Queue**: Real-time job monitoring
- **Clip Management**: Grid/table view with filters
- **Collections**: Organize clips into collections

### 📊 Analytics & Insights
- **Performance Dashboard**: Metrics and KPIs
- **Charts**: Interactive data visualizations
- **Pattern Library**: Viral pattern analysis
- **A/B Testing**: Split testing framework

### 🤖 AI Features
- **Content Ideation**: AI-powered content suggestions
- **Viral Prediction**: Predictive viral scoring
- **Pattern Recognition**: Automated pattern detection
- **Platform Optimization**: Multi-platform optimization

### 📅 Planning Tools
- **Content Calendar**: Schedule and plan content
- **Competitor Analysis**: Track competitors
- **Settings Management**: Comprehensive settings

## 🔒 Default Login

For development, use these credentials:
- **Email**: Any email (e.g., `demo@aurielai.com`)
- **Password**: Any password
- **Note**: This is mock authentication for development

## 🌐 Available Pages

### Dashboard Routes:
- `/dashboard` - Main dashboard
- `/dashboard/upload` - Video upload
- `/dashboard/processing` - Processing queue
- `/dashboard/clips` - Clip management
- `/dashboard/collections` - Collections
- `/dashboard/patterns` - Pattern library
- `/dashboard/analytics` - Analytics
- `/dashboard/ab-testing` - A/B testing
- `/dashboard/calendar` - Content calendar
- `/dashboard/competitors` - Competitor analysis
- `/dashboard/ideation` - AI ideation
- `/dashboard/settings` - Settings

### Authentication:
- `/login` - Login page

## 🎨 UI Components

### Layout Components:
- **Sidebar**: Main navigation
- **Header**: Top bar with search and notifications
- **MobileNav**: Mobile-responsive navigation

### Feature Components:
- **VideoUploader**: Advanced file upload
- **ProcessingQueue**: Job monitoring
- **ClipCard**: Clip display and actions
- **MetricCard**: Performance metrics
- **Charts**: Data visualization

### UI Components:
- **Button**: Various button styles
- **Card**: Content containers
- **Table**: Data tables
- **Form**: Input components
- **Modal**: Dialogs and overlays

## 📱 Responsive Design

The application works on all device sizes:
- **Mobile**: 320px - 768px
- **Tablet**: 768px - 1024px
- **Desktop**: 1024px - 1440px
- **Large Desktop**: 1440px+

## 🔧 Configuration

### Environment Variables:
Create a `.env.local` file in the root directory:
```bash
NEXT_PUBLIC_APP_URL=http://localhost:3000
NEXT_PUBLIC_API_URL=http://localhost:3000/api
```

### Tailwind Configuration:
The project uses Tailwind CSS with:
- Dark theme by default
- Custom color palette
- Responsive breakpoints
- Component variants

## 🐛 Troubleshooting

### Common Issues:

**1. Port 3000 already in use:**
```bash
# Windows
netstat -ano | findstr :3000
taskkill /PID [PID] /F

# macOS/Linux
lsof -ti:3000 | xargs kill -9
```

**2. Node.js version issues:**
```bash
# Check version
node --version

# Should be 18.0.0 or higher
# If not, download from nodejs.org
```

**3. Module not found errors:**
```bash
# Clear cache and reinstall
rm -rf node_modules package-lock.json
npm install
```

**4. Build failures:**
```bash
# Clear Next.js cache
npm run clean
npm run build
```

**5. TypeScript errors:**
```bash
# Check types
npm run type-check
```

### Performance Issues:
- Ensure sufficient RAM (8GB recommended)
- Close unnecessary applications
- Check for antivirus interference
- Try different port: `npm run dev -- -p 3001`

## 🔧 Development Setup

### Code Editor Setup:
Recommended VS Code extensions:
- ES7+ React/Redux/React-Native snippets
- Tailwind CSS IntelliSense
- TypeScript Importer
- Prettier - Code formatter
- ESLint

### Git Configuration:
```bash
git config --global user.name "Your Name"
git config --global user.email "your@email.com"
```

## 🚀 Production Deployment

### Build for Production:
```bash
npm run build
npm run start
```

### Deployment Options:
- **Vercel** (Recommended): `vercel deploy`
- **Netlify**: Connect GitHub repository
- **Docker**: Use included Dockerfile
- **Manual**: Build and serve static files

## 📞 Support

### Getting Help:
1. Check this setup guide
2. Review the `INTEGRATION_DOCS.md`
3. Check the troubleshooting section
4. Create an issue on GitHub

### Support Channels:
- **Documentation**: Check all `.md` files
- **Issues**: GitHub Issues
- **Community**: Project discussions

## 🎯 Next Steps

After successful setup:
1. **Explore Features**: Navigate through all dashboard sections
2. **Test Upload**: Try uploading a video file
3. **Review Analytics**: Check the analytics dashboard
4. **Customize Settings**: Adjust application settings
5. **Integration**: Connect with your backend APIs

## 📄 License

This project is licensed under the MIT License.

## 🙏 Credits

Built with:
- Next.js 14
- React 18
- TypeScript
- Tailwind CSS
- Radix UI
- Lucide React
- Recharts

---

**🎉 Congratulations! You now have Auriel AI running locally.**

For advanced configuration and integration options, see `INTEGRATION_DOCS.md`.